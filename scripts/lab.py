#!/usr/bin/env python3
"""
lab.py — Boîte à outils EVE-NG du workbook (Python 3.9+, bibliothèque standard + PyYAML).

Sous-commandes
  templates                         liste les templates/images vus par EVE-NG (diagnostic)
  build   <chapitre> [--start]      crée le lab dans EVE-NG depuis lab/topology.yaml
                                    (+ startup-configs lab/initial-configs/*.cfg)
  push    <chapitre> <initial|solutions|DOSSIER> [--nodes R1,SW1] [--save]
                                    pousse des configs via les consoles telnet
  break   <chapitre> <TICKET>       injecte la panne d'un ticket de dépannage (sans la révéler)
  reveal  <chapitre> <TICKET>       affiche le contenu d'une panne (spoiler !)
  check   <chapitre> [--level N]    vérifie automatiquement ton lab (fichier checks.py du chapitre)
                                    niveaux 1-2 = labs, 3 = défis, 4 = lab chronométré « format examen »
                                    (résultat ajouté à progress.json ; --sans-log pour l'éviter)
  progress [--chapitre CH]          tableau de bord de ta progression (checks, quiz, tickets)
  ticket  <chapitre> <TICKET> --resolu [--note "..."]
                                    note un ticket comme résolu dans progress.json
  run     <chapitre> <NŒUD> "<commande show>"
                                    exécute une commande et affiche la sortie

<chapitre> = chemin du dossier du chapitre, p. ex. part01-forwarding/ch01-packet-forwarding

Variables d'environnement
  EVE_HOST      adresse IP/nom du serveur EVE-NG (obligatoire)
  EVE_USER      utilisateur EVE (défaut : admin)
  EVE_PASS      mot de passe (sinon demandé de façon masquée)
  EVE_PROTO     https (défaut) ou http
  EVE_INSECURE  1 = accepter le certificat auto-signé d'EVE-NG
  EVE_FOLDER    dossier EVE où créer les labs (défaut : /CCNP-Workbook)

Les nœuds doivent utiliser la console « telnet » (réglage par défaut des templates IOL).
"""
from __future__ import annotations

import argparse
import base64
import getpass
import http.cookiejar
import importlib.util
import json
from datetime import datetime
import os
import re
import select
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML manquant : pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
KINDS = yaml.safe_load((ROOT / "scripts" / "eve_kinds.yaml").read_text(encoding="utf-8"))

GREEN, RED, YELLOW, BOLD, DIM, RESET = "\033[32m", "\033[31m", "\033[33m", "\033[1m", "\033[2m", "\033[0m"
if not sys.stdout.isatty():
    GREEN = RED = YELLOW = BOLD = DIM = RESET = ""


# =========================================================================== #
# API REST EVE-NG
# =========================================================================== #
class EveError(RuntimeError):
    pass


class Eve:
    def __init__(self):
        self.host = os.environ.get("EVE_HOST") or sys.exit("Définis EVE_HOST (ex. export EVE_HOST=192.168.1.50)")
        self.proto = os.environ.get("EVE_PROTO", "https")
        self.user = os.environ.get("EVE_USER", "admin")
        self.password = os.environ.get("EVE_PASS") or getpass.getpass(f"Mot de passe EVE-NG ({self.user}) : ")
        self.folder = "/" + os.environ.get("EVE_FOLDER", "/CCNP-Workbook").strip("/")
        self.base = f"{self.proto}://{self.host}"
        ctx = ssl.create_default_context()
        if os.environ.get("EVE_INSECURE") == "1":
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
            urllib.request.HTTPSHandler(context=ctx),
        )
        self.login()

    # -- bas niveau ---------------------------------------------------------- #
    def req(self, method: str, path: str, payload=None, ok_codes=(200, 201)):
        data = json.dumps(payload).encode() if payload is not None else None
        r = urllib.request.Request(self.base + path, data=data, method=method)
        r.add_header("Content-Type", "application/json")
        try:
            with self.opener.open(r, timeout=30) as resp:
                body = resp.read().decode("utf-8", "replace")
                code = resp.status
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            code = e.code
        except urllib.error.URLError as e:
            raise EveError(f"Impossible de joindre {self.base} : {e.reason}") from None
        try:
            js = json.loads(body) if body else {}
        except json.JSONDecodeError:
            js = {"raw": body}
        if code not in ok_codes:
            raise EveError(f"{method} {path} → HTTP {code} : {js.get('message', body[:200])}")
        return js

    def login(self):
        self.req("POST", "/api/auth/login", {"username": self.user, "password": self.password, "html5": "-1"})

    def lab_path(self, lab: str) -> str:
        return urllib.parse.quote(f"{self.folder}/{lab}.unl")

    # -- haut niveau --------------------------------------------------------- #
    def templates(self):
        return self.req("GET", "/api/list/templates/").get("data", {})

    def ensure_folder(self):
        parent, name = self.folder.rsplit("/", 1)
        try:
            self.req("POST", "/api/folders", {"path": parent or "/", "name": name})
        except EveError:
            pass  # existe déjà

    def lab_exists(self, lab: str) -> bool:
        try:
            self.req("GET", "/api/labs" + self.lab_path(lab))
            return True
        except EveError:
            return False

    def nodes(self, lab: str) -> dict:
        data = self.req("GET", "/api/labs" + self.lab_path(lab) + "/nodes").get("data") or {}
        return {n["name"]: {**n, "id": int(k)} for k, n in data.items()}


# =========================================================================== #
# Console telnet minimaliste (sans telnetlib, retiré de Python 3.13)
# =========================================================================== #
IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240
PROMPT_RE = re.compile(r"(?:^|\n)[ \t]*(?P<host>[A-Za-z0-9_.\-]+)(?P<mode>\([^)\n]*\))?(?P<lvl>[#>]) ?$")
# Prompt d'un WLC AireOS : « (Cisco Controller) > » ou « (WLC1) > » (éventuellement « (config) »)
WLC_PROMPT_RE = re.compile(r"(?:^|\n)[ \t]*\([^)\n]+\)[ \t]*(?:\([^)\n]*\)[ \t]*)?>[ \t]*$")
WLC_USER = os.environ.get("WLC_USER", "admin")
WLC_PASS = os.environ.get("WLC_PASS", "NetCorp123")
# Contrôleurs et cEdge SD-WAN (chapitre 23) : compte défini au premier démarrage
SDWAN_USER = os.environ.get("SDWAN_USER", "admin")
SDWAN_PASS = os.environ.get("SDWAN_PASS", "NetCorp123!")


class Console:
    def __init__(self, host: str, port: int, name: str, timeout: float = 10):
        self.name = name
        try:
            self.sock = socket.create_connection((host, port), timeout=timeout)
        except OSError as e:
            raise EveError(f"{name} : console {host}:{port} injoignable ({e}). Le nœud est-il démarré ?") from None
        self.sock.setblocking(False)
        self.buf = ""
        self.wlc = False
        self.cli = "ios"  # ios | viptela (Manager, Controller, Validator) | sdwan-xe (cEdge en mode contrôleur)

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass

    def write(self, s: str):
        self.sock.sendall(s.encode())

    def _read_chunk(self, wait: float) -> str:
        r, _, _ = select.select([self.sock], [], [], wait)
        if not r:
            return ""
        raw = self.sock.recv(65536)
        if not raw:
            raise EveError(f"{self.name} : connexion console fermée")
        out = bytearray()
        i = 0
        while i < len(raw):
            b = raw[i]
            if b == IAC and i + 1 < len(raw):
                cmd = raw[i + 1]
                if cmd in (DO, DONT, WILL, WONT) and i + 2 < len(raw):
                    opt = raw[i + 2]
                    reply = WONT if cmd == DO else DONT if cmd == WILL else None
                    if reply:
                        self.sock.sendall(bytes([IAC, reply, opt]))
                    i += 3
                    continue
                if cmd == SB:
                    end = raw.find(bytes([IAC, SE]), i)
                    i = end + 2 if end != -1 else len(raw)
                    continue
                i += 2
                continue
            out.append(b)
            i += 1
        return out.decode("utf-8", "replace").replace("\r", "").replace("\x08", "")

    def read_until_prompt(self, timeout: float = 30) -> str:
        """Lit jusqu'à un prompt IOS ; gère --More--, dialogues initiaux, confirmations."""
        deadline = time.time() + timeout
        data = ""
        while time.time() < deadline:
            chunk = self._read_chunk(0.3)
            if not chunk:
                continue
            data += chunk
            tail = data[-200:]
            if "--More--" in tail:
                data = data.replace("--More--", "")
                self.write(" ")
            if WLC_PROMPT_RE.search(data):
                self.wlc = True
                return data
            if PROMPT_RE.search(data):
                return data
            if re.search(r"(?:^|\n)User:\s*$", tail):
                self.write(WLC_USER + "\r")
                continue
            if self.wlc_login_pending(tail):
                self.write(WLC_PASS + "\r")
                continue
            if self.cli != "ios":
                if re.search(r"(?:^|\n)\S*\s*(?:login|Username):\s*$", tail):
                    self.write(SDWAN_USER + "\r")
                    continue
                if re.search(r"(?:^|\n)\s*Password:\s*$", tail):
                    self.write(SDWAN_PASS + "\r")
                    continue
            if re.search(r"\(y/n\)\s*$", tail, re.I):
                self.write("y\r")
                continue
            if re.search(r"initial configuration dialog\?.*\[yes/no\]:\s*$", tail, re.S):
                self.write("no\r")
            elif re.search(r"terminate autoinstall\?.*\[yes\]:\s*$", tail, re.S):
                self.write("yes\r")
            elif re.search(r"(?:replace them|remove these keys)\?\s*\[yes/no\]:\s*$", tail):
                self.write("yes\r")  # crypto key generate rsa : clés déjà présentes
            elif re.search(r"Press RETURN to get started!?\s*$", tail):
                self.write("\r")
            elif re.search(r"\[confirm\]\s*$", tail) or re.search(r"\[[\w\-./]+\]\?\s*$", tail):
                self.write("\r")
        raise EveError(f"{self.name} : pas de prompt après {timeout}s (dernier texte : {data[-120:]!r})")

    @staticmethod
    def wlc_login_pending(tail: str) -> bool:
        """« Password: » juste après une saisie d'utilisateur WLC (les IOL du workbook n'ont pas de mot de passe)."""
        return bool(re.search(r"User:[^\n]*\n\s*Password:\s*$", tail))

    def sync(self):
        """Ramène la console au mode privilégié et désactive la pagination."""
        for _ in range(6):
            self.write("\r")
            try:
                out = self.read_until_prompt(8)
            except EveError:
                continue
            if self.wlc:
                self.cmd("config paging disable")
                return
            m = PROMPT_RE.search(out)
            if m and m.group("mode"):
                self.write("end\r")
                continue
            if m and m.group("lvl") == ">":
                self.write("enable\r")
                time.sleep(0.5)
                continue
            if m and m.group("lvl") == "#":
                if self.cli == "viptela":
                    self.cmd("paginate false")
                    self.cmd("screen-width 512")
                    return
                self.cmd("terminal length 0")
                self.cmd("terminal width 0")
                return
        raise EveError(f"{self.name} : impossible d'obtenir le prompt « # » (mot de passe enable ?)")

    def cmd(self, command: str, timeout: float = 60) -> str:
        # vide ce qui traîne (logs…)
        while self._read_chunk(0.05):
            pass
        self.write(command + "\r")
        out = self.read_until_prompt(timeout)
        lines = out.split("\n")
        # retire l'écho de la commande et le prompt final
        if lines and command.strip() and command.strip()[:20] in lines[0]:
            lines = lines[1:]
        if lines and (PROMPT_RE.search("\n" + lines[-1]) or WLC_PROMPT_RE.search("\n" + lines[-1])):
            lines = lines[:-1]
        return "\n".join(lines).strip("\n")

    def configure(self, lines: list[str]) -> list[str]:
        errors = []
        if self.wlc:
            # AireOS : pas de mode configuration, chaque ligne « config … » est une commande
            for line in lines:
                out = self.cmd(line.strip(), timeout=30)
                if re.search(r"Incorrect (usage|input)|Invalid|Error|not allowed|Request failed", out, re.I):
                    errors.append(f"{line.strip()}  →  {out.strip().splitlines()[-1] if out.strip() else '?'}")
            return errors
        if self.cli in ("viptela", "sdwan-xe"):
            # Viptela et cEdge SD-WAN : configuration transactionnelle, validée par commit
            self.cmd("config" if self.cli == "viptela" else "config-transaction")
            for line in lines:
                out = self.cmd(line, timeout=30)
                if re.search(r"syntax error|^\s*Error|% Invalid|unknown command|incomplete", out, re.M | re.I):
                    errors.append(f"{line.strip()}  →  {out.strip().splitlines()[-1] if out.strip() else '?'}")
            out = self.cmd("commit", timeout=120)
            if re.search(r"Aborted|failed|Error", out, re.I):
                errors.append(f"commit  →  {out.strip().splitlines()[-1]}")
            self.cmd("end")
            return errors
        self.cmd("configure terminal")
        for line in lines:
            out = self.cmd(line, timeout=30)
            if re.search(r"^\s*%(?! ?(Warning|NOTE))", out, re.M) or re.search(r"^\s*\^", out, re.M):
                errors.append(f"{line.strip()}  →  {out.strip().splitlines()[-1] if out.strip() else '?'}")
        self.cmd("end")
        return errors


# =========================================================================== #
# Utilitaires chapitre
# =========================================================================== #
def chapter_dir(arg: str) -> Path:
    p = (Path.cwd() / arg).resolve()
    if not (p / "lab" / "topology.yaml").exists():
        p2 = (ROOT / arg).resolve()
        if (p2 / "lab" / "topology.yaml").exists():
            return p2
        sys.exit(f"Introuvable : {arg}/lab/topology.yaml")
    return p


def load_topology(ch: Path) -> dict:
    return yaml.safe_load((ch / "lab" / "topology.yaml").read_text(encoding="utf-8"))


def iface_id(kind: dict, name: str) -> tuple[int, int]:
    """Renvoie (id d'interface EVE, nb de groupes IOL requis)."""
    if kind["type"] == "iol":
        m = re.fullmatch(r"(?:e|et|eth|ethernet)(\d+)/(\d+)", name.strip().lower())
        if not m:
            raise ValueError(f"Interface IOL invalide : {name} (attendu eX/Y)")
        slot, port = int(m.group(1)), int(m.group(2))
        return slot + 16 * port, slot + 1
    m = re.search(r"(\d+)$", name)
    if not m:
        raise ValueError(f"Interface invalide : {name}")
    return int(m.group(1)) - int(kind.get("if_offset", 0)), 0


def parse_cfg_sections(text: str) -> dict[str, list[str]]:
    """Fichier multi-nœuds : sections introduites par '### NOM'."""
    sections: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        m = re.match(r"^###\s*(\S+)", line)
        if m:
            current = m.group(1)
            sections[current] = []
        elif current and line.strip() and not line.lstrip().startswith("#"):
            sections[current].append(line.rstrip())
    return sections


def config_lines(text: str) -> list[str]:
    out = []
    for line in text.splitlines():
        s = line.rstrip()
        if not s.strip() or s.strip() in ("!", "end") or s.lstrip().startswith("!"):
            continue
        out.append(s)
    return out


TOKEN_RE = re.compile(r"\{\{mac:([A-Za-z0-9_\-]+)\}\}")


def resolve_tokens(eve: "Eve", lab: str, lines: list[str]) -> list[str]:
    """Remplace {{mac:NŒUD}} par l'adresse MAC de mobilité d'un WLC (1re ligne de show mobility summary)."""
    wanted = sorted({m for line in lines for m in TOKEN_RE.findall(line)})
    if not wanted:
        return lines
    macs = {}
    for node, con in consoles_for(eve, lab, wanted).items():
        out = con.cmd("show mobility summary")
        con.close()
        m = re.search(r"^\s*([0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5})\s+\d+\.\d+\.\d+\.\d+", out, re.M)
        if not m:
            raise EveError(f"{node} : MAC de mobilité introuvable dans « show mobility summary »")
        macs[node] = m.group(1)
    return [TOKEN_RE.sub(lambda mm: macs[mm.group(1)], line) for line in lines]


def consoles_for(eve: Eve, lab: str, names: list[str]) -> dict[str, Console]:
    nodes = eve.nodes(lab)
    res = {}
    for name in names:
        if name not in nodes:
            raise EveError(f"Nœud {name} absent du lab {lab}")
        url = nodes[name].get("url", "")
        m = re.search(r":(\d+)$", url)
        if not m:
            raise EveError(f"{name} : URL console inattendue {url!r} (console telnet requise)")
        c = Console(eve.host, int(m.group(1)), name)
        c.cli = next((k.get("cli", "ios") for k in KINDS.values()
                      if k.get("image") == nodes[name].get("image") and k.get("template") == nodes[name].get("template")), "ios")
        c.sync()
        res[name] = c
    return res


# =========================================================================== #
# Sous-commandes
# =========================================================================== #
def cmd_templates(_args):
    eve = Eve()
    for k, v in sorted(eve.templates().items()):
        print(f"{k:20} {v}")


def cmd_build(args):
    ch = chapter_dir(args.chapter)
    topo = load_topology(ch)
    lab = topo["eve"]["lab"]
    eve = Eve()
    eve.ensure_folder()
    if eve.lab_exists(lab):
        if not args.force:
            sys.exit(f"Le lab {eve.folder}/{lab}.unl existe déjà (utilise --force pour le recréer).")
        eve.req("DELETE", "/api/labs" + eve.lab_path(lab))
    eve.req(
        "POST",
        "/api/labs",
        {
            "path": eve.folder,
            "name": lab,
            "version": "1",
            "author": "CCNP_CCIE_Enterprise_Core workbook",
            "description": topo["eve"].get("description", ""),
            "body": "",
        },
    )
    base = "/api/labs" + eve.lab_path(lab)
    # nombre de groupes d'interfaces IOL nécessaires par nœud
    topo["links"] = [lk for lk in topo["links"] if lk.get("eve") is not False]
    need_slots: dict[str, int] = {}
    for link in topo["links"]:
        for end, iface in (("a", "ai"), ("b", "bi")):
            kind = KINDS[topo["nodes"][link[end]]["kind"]]
            if kind["type"] == "network":
                continue
            _, slots = iface_id(kind, link[iface])
            need_slots[link[end]] = max(need_slots.get(link[end], 1), slots)

    ids = {}
    cfg_dir = ch / "lab" / "initial-configs"
    for name, n in topo["nodes"].items():
        kind = KINDS[n["kind"]]
        if kind["type"] == "network":
            continue  # nuage EVE-NG (Cloud1…) : créé avec ses liens
        cfg_file = cfg_dir / f"{name}.cfg"
        if kind.get("no_startup_config"):
            # vWLC, ISE… : pas d'injection de configuration (assistant au 1er démarrage) ; utiliser « push » ensuite
            cfg_file = cfg_dir / f"{name}.__none__"
        payload = {
            "type": kind["type"],
            "template": kind["template"],
            "image": kind["image"],
            "name": name,
            "icon": kind.get("icon", "Router.png"),
            "left": str(int(n["x"])),
            "top": str(int(n["y"])),
            "ram": str(kind.get("ram", 1024)),
            "console": "telnet",
            "delay": "0",
            "count": "1",
            "postfix": 0,
            "config": "1" if cfg_file.exists() else "0",
        }
        if kind["type"] == "iol":
            payload.update({"nvram": str(kind.get("nvram", 1024)), "ethernet": str(need_slots.get(name, 1)), "serial": "0"})
        else:
            payload.update({"cpu": str(kind.get("cpu", 1)), "ethernet": str(kind.get("ethernet", 4))})
        res = eve.req("POST", base + "/nodes", payload)
        node_id = int((res.get("data") or {}).get("id"))
        ids[name] = node_id
        if cfg_file.exists():
            eve.req("PUT", f"{base}/configs/{node_id}", {"id": node_id, "data": cfg_file.read_text(encoding="utf-8")})
        print(f"  + nœud {name:6} ({n['kind']}) id={node_id}")

    clouds: dict[str, int] = {}
    for i, link in enumerate(topo["links"], 1):
        a, b = topo["nodes"][link["a"]], topo["nodes"][link["b"]]
        cloud = next((link[e] for e in ("a", "b") if KINDS[topo["nodes"][link[e]]["kind"]]["type"] == "network"), None)
        if cloud and cloud in clouds:
            net_id = clouds[cloud]
        else:
            ckind = KINDS[topo["nodes"][cloud]["kind"]] if cloud else None
            res = eve.req(
                "POST",
                base + "/networks",
                {
                    "count": "1",
                    "visibility": "1" if cloud else "0",
                    "name": cloud if cloud else f"{link['a']}_{link['ai']}--{link['b']}_{link['bi']}",
                    "type": ckind["network"] if ckind else "bridge",
                    "left": str(int(topo["nodes"][cloud]["x"] if cloud else (a["x"] + b["x"]) / 2)),
                    "top": str(int(topo["nodes"][cloud]["y"] if cloud else (a["y"] + b["y"]) / 2)),
                    "postfix": 0,
                },
            )
            net_id = int((res.get("data") or {}).get("id"))
            if cloud:
                clouds[cloud] = net_id
        for end, iface in (("a", "ai"), ("b", "bi")):
            kind = KINDS[topo["nodes"][link[end]]["kind"]]
            if kind["type"] == "network":
                continue
            if_id, _ = iface_id(kind, link[iface])
            eve.req("PUT", f"{base}/nodes/{ids[link[end]]}/interfaces", {str(if_id): str(net_id)})
        print(f"  + lien {link['a']} {link['ai']} ↔ {link['b']} {link['bi']}")

    print(f"{GREEN}Lab créé : {eve.folder}/{lab}.unl{RESET}")
    if args.start:
        eve.req("GET", base + "/nodes/start")
        print("Nœuds démarrés (compte 1 à 2 min pour le boot des IOL).")


def cmd_push(args):
    ch = chapter_dir(args.chapter)
    topo = load_topology(ch)
    lab = topo["eve"]["lab"]
    src = {"initial": ch / "lab" / "initial-configs", "solutions": ch / "lab" / "solutions"}.get(args.source, Path(args.source))
    files = {p.stem: p for p in sorted(src.glob("*.cfg"))}
    if args.nodes:
        wanted = args.nodes.split(",")
        files = {k: v for k, v in files.items() if k in wanted}
    if not files:
        sys.exit(f"Aucun .cfg dans {src}")
    eve = Eve()
    cons = consoles_for(eve, lab, list(files))
    total_err = 0
    for name, path in files.items():
        lines = resolve_tokens(eve, lab, config_lines(path.read_text(encoding="utf-8")))
        print(f"→ {name} : {len(lines)} lignes…", end="", flush=True)
        errors = cons[name].configure(lines)
        if args.save:
            cons[name].cmd("write memory", timeout=60)
        print(f" {GREEN}ok{RESET}" if not errors else f" {YELLOW}{len(errors)} avertissement(s){RESET}")
        for e in errors:
            print(f"    {DIM}{e}{RESET}")
        total_err += len(errors)
        cons[name].close()
    if total_err:
        print(f"{YELLOW}Certaines lignes ont été refusées : vérifie-les (commande non supportée par l'image ?).{RESET}")


def ticket_file(ch: Path, ticket: str) -> Path:
    p = ch / "tickets" / "pannes" / f"{ticket.upper()}.b64"
    if not p.exists():
        sys.exit(f"Ticket inconnu : {p}")
    return p


def cmd_break(args):
    ch = chapter_dir(args.chapter)
    lab = load_topology(ch)["eve"]["lab"]
    text = base64.b64decode(ticket_file(ch, args.ticket).read_text()).decode()
    sections = parse_cfg_sections(text)
    eve = Eve()
    cons = consoles_for(eve, lab, list(sections))
    for name, lines in sections.items():
        cons[name].configure(resolve_tokens(eve, lab, lines))
        cons[name].close()
    print(f"{YELLOW}Panne {args.ticket.upper()} injectée.{RESET} Lis l'énoncé du ticket dans le README et dépanne !")


def cmd_reveal(args):
    ch = chapter_dir(args.chapter)
    print(base64.b64decode(ticket_file(ch, args.ticket).read_text()).decode())


class CheckContext:
    def __init__(self, eve: Eve, lab: str):
        self.eve, self.lab = eve, lab
        self.cons: dict[str, Console] = {}
        self.cache: dict[tuple, str] = {}
        self.results: list[tuple[bool, str, str | None]] = []

    def run(self, node: str, command: str, timeout: float = 60) -> str:
        key = (node, command)
        if key not in self.cache:
            if node not in self.cons:
                self.cons.update(consoles_for(self.eve, self.lab, [node]))
            self.cache[key] = self.cons[node].cmd(command, timeout=timeout)
        return self.cache[key]

    def ok(self, cond, message: str, hint: str | None = None) -> bool:
        self.results.append((bool(cond), message, hint))
        mark = f"{GREEN}✔{RESET}" if cond else f"{RED}✘{RESET}"
        print(f"   {mark} {message}")
        if not cond and hint:
            print(f"      {DIM}↳ indice : {hint}{RESET}")
        return bool(cond)

    def ping(self, node: str, target: str, repeat: int = 5, min_rate: int = 60,
             source: str | None = None, vrf: str | None = None) -> bool:
        cmd = f"ping {'vrf ' + vrf + ' ' if vrf else ''}{target}"
        if source:
            cmd += f" source {source}"
        out = self.run(node, f"{cmd} repeat {repeat} timeout 1", timeout=30 + repeat * 2)
        m = re.search(r"Success rate is (\d+) percent", out)
        return bool(m and int(m.group(1)) >= min_rate)

    def trace(self, node: str, target: str, source: str | None = None) -> list[str]:
        """Liste des adresses des sauts d'un traceroute numérique (1 sonde par saut)."""
        cmd = f"traceroute {target}" + (f" source {source}" if source else "") + " numeric timeout 1 probe 1 ttl 1 8"
        out = self.run(node, cmd, timeout=60)
        return re.findall(r"^\s*\d+\s+(\d+\.\d+\.\d+\.\d+)", out, re.M)

    def close(self):
        for c in self.cons.values():
            c.close()


PROGRESS = ROOT / "progress.json"
LEVEL_NAMES = {1: "Niveau 1 (guidé)", 2: "Niveau 2 (autonome)", 3: "Niveau 3 (défis)", 4: "Niveau 4 (lab examen)"}


def progress_load() -> dict:
    if PROGRESS.exists():
        try:
            return json.loads(PROGRESS.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"quiz": [], "checks": [], "tickets": []}


def progress_append(kind: str, entry: dict):
    data = progress_load()
    data.setdefault(kind, []).append({"date": datetime.now().isoformat(timespec="minutes"), **entry})
    PROGRESS.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def chapter_key(ch: Path) -> str:
    return ch.relative_to(ROOT).as_posix() if ch.is_relative_to(ROOT) else ch.name


def cmd_check(args):
    ch = chapter_dir(args.chapter)
    lab = load_topology(ch)["eve"]["lab"]
    spec = importlib.util.spec_from_file_location("checks", ch / "checks.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    eve = Eve()
    ctx = CheckContext(eve, lab)
    try:
        for level, title, fn in mod.CHECKS:
            if args.level == 4 and level != 4:
                continue  # le lab chronométré est un scénario à part : on ne vérifie que lui
            if args.level and level > args.level:
                continue
            if not args.level and level == 4:
                continue  # sans --level : niveaux 1 à 3 seulement
            print(f"{BOLD}[Niveau {level}] {title}{RESET}")
            try:
                fn(ctx)
            except EveError as e:
                ctx.ok(False, f"erreur d'exécution : {e}")
    finally:
        ctx.close()
    good = sum(1 for r in ctx.results if r[0])
    total = len(ctx.results)
    color = GREEN if good == total else YELLOW if good >= total * 0.7 else RED
    print(f"\n{BOLD}Score : {color}{good}/{total}{RESET}")
    if total and not getattr(args, "sans_log", False):
        progress_append("checks", {"chapitre": chapter_key(ch), "niveau_max": args.level or max(l for l, _, _ in mod.CHECKS),
                                   "score": good, "total": total})


def cmd_ticket(args):
    ch = chapter_dir(args.chapter)
    if not args.resolu:
        sys.exit("Usage : lab.py ticket <chapitre> <TICKET> --resolu [--note \"commande décisive\"]")
    ticket_file(ch, args.ticket)  # vérifie que le ticket existe
    progress_append("tickets", {"chapitre": chapter_key(ch), "ticket": args.ticket.upper(), "note": args.note or ""})
    print(f"{GREEN}✔{RESET} {args.ticket.upper()} noté comme résolu pour {ch.name}"
          + (f" — « {args.note} »" if args.note else "") + ".")


def cmd_progress(args):
    data = progress_load()
    chapters = sorted({c.parent.name + "/" + c.name for c in ROOT.glob("part*/ch*") if c.is_dir()})
    if args.chapitre:
        want = chapter_dir(args.chapitre)
        chapters = [c for c in chapters if c == chapter_key(want)]
    best_check: dict[str, dict[int, tuple[int, int, str]]] = {}
    for e in data.get("checks", []):
        lvl = int(e.get("niveau_max") or 0)
        cur = best_check.setdefault(e["chapitre"], {})
        prev = cur.get(lvl)
        if prev is None or e["score"] / max(e["total"], 1) >= prev[0] / max(prev[1], 1):
            cur[lvl] = (e["score"], e["total"], e["date"][:10])
    best_quiz: dict[str, tuple[int, int, str]] = {}
    for e in data.get("quiz", []):
        for chs, (g, t) in (e.get("chapitres") or {}).items():
            key = str(chs)
            prev = best_quiz.get(key)
            if prev is None or g / max(t, 1) > prev[0] / max(prev[1], 1):
                best_quiz[key] = (g, t, e["date"][:10])
    tickets: dict[str, set] = {}
    for e in data.get("tickets", []):
        tickets.setdefault(e["chapitre"], set()).add(e["ticket"])

    def cell(v):
        if not v:
            return f"{DIM}  ·  {RESET}"
        g, t, _ = v
        c = GREEN if g == t else YELLOW if g >= 0.7 * t else RED
        return f"{c}{g:>2}/{t:<2}{RESET}"

    print(f"{BOLD}{'Chapitre':<44} {'N1':^6} {'N2':^6} {'N3':^6} {'N4':^6} {'Quiz':^8} {'Tickets':^8}{RESET}")
    for c in chapters:
        num = c.split("/")[1][2:4].lstrip("0") or "0"
        bc = best_check.get(c, {})
        q = best_quiz.get(num)
        qcell = f"{DIM}   ·   {RESET}" if not q else (
            f"{GREEN if q[0] / q[1] >= 0.8 else YELLOW if q[0] / q[1] >= 0.6 else RED}{100 * q[0] // q[1]:>4} %{RESET} ")
        nt = len(tickets.get(c, ()))
        tdir = ROOT / c / "tickets" / "pannes"
        total_t = len(list(tdir.glob("T*.b64"))) if tdir.exists() else 0
        tcell = f"{DIM}   ·   {RESET}" if not total_t else (
            f"{GREEN if nt == total_t else YELLOW if nt else DIM}{nt:>3}/{total_t:<3}{RESET}")
        print(f"{c:<44} {cell(bc.get(1)):^6} {cell(bc.get(2)):^6} {cell(bc.get(3)):^6} {cell(bc.get(4)):^6} {qcell:^8} {tcell:^8}")
    print(f"\n{DIM}Checks : meilleur score pour chaque niveau demandé (--level). Quiz : meilleur % par chapitre. "
          f"Tickets : notés via `lab.py ticket <ch> T1 --resolu`.{RESET}")


def cmd_run(args):
    ch = chapter_dir(args.chapter)
    lab = load_topology(ch)["eve"]["lab"]
    eve = Eve()
    c = consoles_for(eve, lab, [args.node])[args.node]
    print(c.cmd(args.command))
    c.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("templates").set_defaults(fn=cmd_templates)
    p = sub.add_parser("build")
    p.add_argument("chapter")
    p.add_argument("--start", action="store_true", help="démarrer les nœuds après création")
    p.add_argument("--force", action="store_true", help="supprimer et recréer le lab s'il existe")
    p.set_defaults(fn=cmd_build)
    p = sub.add_parser("push")
    p.add_argument("chapter")
    p.add_argument("source", help="initial | solutions | chemin d'un dossier de .cfg")
    p.add_argument("--nodes", help="liste de nœuds séparés par des virgules")
    p.add_argument("--save", action="store_true", help="write memory après la configuration")
    p.set_defaults(fn=cmd_push)
    for name, fn in (("break", cmd_break), ("reveal", cmd_reveal)):
        p = sub.add_parser(name)
        p.add_argument("chapter")
        p.add_argument("ticket")
        p.set_defaults(fn=fn)
    p = sub.add_parser("check")
    p.add_argument("chapter")
    p.add_argument("--level", type=int, default=0, help="jusqu'à ce niveau (1, 2, 3) ; 4 = le lab chronométré seul ; défaut : 1 à 3")
    p.add_argument("--sans-log", action="store_true", help="ne pas enregistrer le résultat dans progress.json")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("ticket")
    p.add_argument("chapter")
    p.add_argument("ticket")
    p.add_argument("--resolu", action="store_true")
    p.add_argument("--note", help="la commande décisive, pour ton carnet")
    p.set_defaults(fn=cmd_ticket)
    p = sub.add_parser("progress")
    p.add_argument("--chapitre", help="limiter à un chapitre")
    p.set_defaults(fn=cmd_progress)
    p = sub.add_parser("run")
    p.add_argument("chapter")
    p.add_argument("node")
    p.add_argument("command")
    p.set_defaults(fn=cmd_run)
    args = ap.parse_args()
    try:
        args.fn(args)
    except EveError as e:
        sys.exit(f"{RED}Erreur : {e}{RESET}")
    except KeyboardInterrupt:
        sys.exit(130)


if __name__ == "__main__":
    main()
