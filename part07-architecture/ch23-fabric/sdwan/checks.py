"""
Vérifications automatiques — Chapitre 23, partie SD-WAN (Catalyst SD-WAN 20.9)
Lancement :  python3 scripts/lab.py check part07-architecture/ch23-fabric/sdwan [--level 1|2]
Identifiants des consoles SD-WAN : variables SDWAN_USER / SDWAN_PASS (défaut admin / NetCorp123!).
Support SD-WAN de lab.py expérimental.
"""
import re


def up_lines(out, peer):
    return [line for line in out.splitlines() if re.match(rf"\s*{peer}\b", line) and re.search(r"\bup\b", line)]


def l1_controllers(ctx):
    for node, n in (("VMANAGE", 1), ("VSMART", 2), ("VBOND", 3)):
        ctx.ok(ctx.ping("INET", f"100.64.0.{n}"), f"Underlay : INET joint {node} (100.64.0.{n})")
    cc = ctx.run("VSMART", "show control connections")
    ctx.ok(up_lines(cc, "vbond"), "Controller (vSmart) : connexion de contrôle Up avec le Validator",
           "même organization-name partout, certificat installé, controller ajouté dans le Manager")
    ctx.ok(up_lines(cc, "vmanage"), "Controller (vSmart) : connexion de contrôle Up avec le Manager")
    oc = ctx.run("VBOND", "show orchestrator connections")
    ctx.ok(up_lines(oc, "vsmart") and up_lines(oc, "vmanage"), "Validator : Controller et Manager connectés")


def l2_edges(ctx):
    for ce in ("CE1", "CE2"):
        cc = ctx.run(ce, "show sdwan control connections")
        ctx.ok(up_lines(cc, "vsmart"), f"{ce} : connexion DTLS Up avec le Controller",
               "controller-mode, certificat racine installé, activation (chassis-number + token), organization-name, vbond")
        ctx.ok(up_lines(cc, "vmanage"), f"{ce} : connexion Up avec le Manager")
        omp = ctx.run(ce, "show sdwan omp peers")
        ctx.ok(re.search(r"10\.255\.0\.2\s.*\bup\b", omp), f"{ce} : pair OMP 10.255.0.2 (Controller) up")
        bfd = ctx.run(ce, "show sdwan bfd sessions")
        sessions = [line for line in bfd.splitlines() if re.search(r"\bup\b", line)]
        colors = [tuple(re.findall(r"\b(biz-internet|mpls)\b", line)[:2]) for line in sessions]
        ctx.ok(sorted(colors) == [("biz-internet", "biz-internet"), ("mpls", "mpls")],
               f"{ce} : exactement deux sessions BFD Up (biz-internet ↔ biz-internet, mpls ↔ mpls)",
               "color mpls restrict : pas de tunnel entre couleurs différentes ; transport MPLS joignable")
    r1 = ctx.run("CE1", "show sdwan omp routes vpn 10")
    ctx.ok(re.search(r"172\.17\.10\.0/24.*\bC,I,R\b", r1), "CE1 : route de l'agence (172.17.10.0/24) reçue par OMP, installée",
           "le VPN 10 de CE2 doit exister (vrf definition 10) et son LAN être up")
    ctx.ok(ctx.ping("PC1", "172.17.10.11"), "PC1 (siège) → PC2 (agence) à travers la fabric SD-WAN")


CHECKS = [
    (1, "Contrôleurs : Manager, Controller, Validator", l1_controllers),
    (2, "cEdge : contrôle, OMP, BFD et données", l2_edges),
]
