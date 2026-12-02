"""
Vérifications automatiques — Chapitre 4 (MST)
Lancement :  python3 scripts/lab.py check part02-layer2/ch04-mst [--level 1|2]
"""
import re

REGION = ["SW1", "SW2", "SW3", "SW4", "SW5"]
INTERNAL = {"Et0/0", "Et0/1", "Et0/2"}  # ports inter-switchs internes à la région


def mst_ports(out: str) -> dict:
    res = {}
    for line in out.splitlines():
        m = re.match(r"^(\S+)\s+(Root|Desg|Altn|Back|Mstr)\s+(\S+)\s+\d+\s+[\d.]+\s*(.*)$", line)
        if m:
            res[m.group(1)] = (m.group(2), m.group(3), m.group(4))
    return res


def norm_region(out: str) -> str:
    """Nom, révision et mapping, normalisés pour comparaison."""
    name = re.search(r"Name\s+\[([^\]]*)\]", out)
    rev = re.search(r"Revision\s+(\d+)", out)
    maps = re.findall(r"^(\d+)\s+([\d,\-]+)\s*$", out, re.M)
    return f"{name.group(1) if name else '?'}|{rev.group(1) if rev else '?'}|{sorted(maps)}"


def l1_region(ctx):
    regions = {}
    for sw in REGION:
        s = ctx.run(sw, "show spanning-tree summary")
        ctx.ok(re.search(r"Switch is in mst mode", s), f"{sw} : mode MST", "spanning-tree mode mst")
        regions[sw] = norm_region(ctx.run(sw, "show spanning-tree mst configuration"))
    ref = regions["SW1"]
    ctx.ok("NETCORP|1|" in ref, "SW1 : région NETCORP, révision 1")
    for sw in REGION[1:]:
        ctx.ok(regions[sw] == ref, f"{sw} : configuration de région identique à SW1",
               "nom (sensible à la casse), révision ET mapping doivent être identiques")
    m = ctx.run("SW1", "show spanning-tree mst configuration")
    ctx.ok(re.search(r"^1\s+10,30\s*$", m, re.M) and re.search(r"^2\s+20,40\s*$", m, re.M),
           "Mapping : MST1 = 10,30 · MST2 = 20,40")
    s6 = ctx.run("SW6", "show spanning-tree summary")
    ctx.ok(re.search(r"rapid-pvst mode", s6), "SW6 reste en rapid-pvst (hors région)")


def l1_roots(ctx):
    ctx.ok(re.search(r"Root\s+this switch for the CIST", ctx.run("SW1", "show spanning-tree mst 0")),
           "MST0 (IST/CIST) : SW1 est root", "spanning-tree mst 0 priority 0 sur SW1")
    ctx.ok(re.search(r"Root\s+this switch for MST1", ctx.run("SW2", "show spanning-tree mst 1")),
           "MST1 : SW2 est root", "spanning-tree mst 1 priority 0 sur SW2")
    ctx.ok(re.search(r"Root\s+this switch for MST2", ctx.run("SW3", "show spanning-tree mst 2")),
           "MST2 : SW3 est root", "spanning-tree mst 2 priority 0 sur SW3")


def l1_boundary(ctx):
    for sw in ("SW4", "SW5"):
        out = ctx.run(sw, "show spanning-tree mst interface Ethernet1/1")
        ctx.ok(re.search(r"Boundary\s*:\s*boundary", out, re.I), f"{sw} e1/1 : port de frontière de région")


def l1_reach(ctx):
    ctx.ok(ctx.ping("PC1", "172.16.10.12"), "PC1 ↔ PC2 (VLAN 10, MST1)")
    ctx.ok(ctx.ping("PC3", "172.16.20.14"), "PC3 ↔ PC4 (VLAN 20, MST2)")
    ctx.ok(ctx.ping("PC5", "172.16.10.11"), "PC5 (hors région) ↔ PC1")
    ctx.ok(ctx.ping("SW4", "172.16.99.105"), "SW4 ↔ SW5 en VLAN 99 (IST)")


def _blocked(ctx, inst):
    res = set()
    for sw in REGION:
        for intf, (role, _st, _t) in mst_ports(ctx.run(sw, f"show spanning-tree mst {inst}")).items():
            if role in ("Altn", "Back") and intf in INTERNAL:
                res.add(f"{sw} {intf}")
    return res


def l2_trees(ctx):
    b1 = _blocked(ctx, 1)
    ctx.ok(b1 == {"SW1 Et0/1", "SW5 Et0/1", "SW5 Et0/2"}, f"MST1 : ports bloqués = {sorted(b1)}",
           "attendu SW1 Et0/1, SW5 Et0/1, SW5 Et0/2 (voir le corrigé du Lab 1.5)")
    b2 = _blocked(ctx, 2)
    ctx.ok(b2 == {"SW1 Et0/0", "SW4 Et0/1", "SW4 Et0/2"}, f"MST2 : ports bloqués = {sorted(b2)}",
           "attendu SW1 Et0/0, SW4 Et0/1, SW4 Et0/2")
    for sw in REGION + ["SW6"]:
        inc = ctx.run(sw, "show spanning-tree inconsistentports")
        m = re.search(r"Number of inconsistent ports.*?:\s*(\d+)", inc)
        ctx.ok(m and m.group(1) == "0", f"{sw} : aucun port incohérent (PVST simulation OK)")
    tr = ctx.run("SW4", "show interfaces trunk")
    ctx.ok(len(re.findall(r"^Et(0/[0-2]|1/1)\s+on\s+802\.1q\s+trunking", tr, re.M)) == 4,
           "SW4 : les 4 trunks sont rétablis après les expériences 2.2/2.3")


def _vlan_set(spec: str) -> set:
    out = set()
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.update(range(int(a), int(b) + 1))
        elif part.strip():
            out.add(int(part))
    return out


def l4_exam(ctx):
    """Lab chronométré (§14) : région NETCORP-HQ rév. 10, plages futures, VLAN 99 dans MST1."""
    digests = set()
    for sw in REGION:
        ctx.ok(re.search(r"Switch is in mst mode", ctx.run(sw, "show spanning-tree summary")), f"Ex. 1 : {sw} en mode MST")
        cfg = ctx.run(sw, "show spanning-tree mst configuration digest")
        m = re.search(r"Digest\s+(0x[0-9A-Fa-f]+)", cfg)
        digests.add(m.group(1) if m else sw)
    ctx.ok(len(digests) == 1, "Ex. 1 : un seul digest pour SW1 à SW5", "nom (casse !), révision et mapping identiques")
    cfg = ctx.run("SW1", "show spanning-tree mst configuration")
    ctx.ok(re.search(r"Name\s+\[NETCORP-HQ\]", cfg) and re.search(r"Revision\s+10\b", cfg), "Ex. 1 : région NETCORP-HQ, révision 10")
    maps = {int(i): _vlan_set(v) for i, v in re.findall(r"^(\d+)\s+([\d,\-]+)\s*$", cfg, re.M)}
    i1, i2 = maps.get(1, set()), maps.get(2, set())
    ctx.ok({10, 20}.issubset(i1) and {30, 40}.issubset(i2), "Ex. 1 : 10/20 → instance 1, 30/40 → instance 2")
    ctx.ok(set(range(11, 20)).issubset(i1) and set(range(21, 30)).issubset(i1), "Ex. 1 : plages futures 11-19 et 21-29 déjà dans l'instance 1",
           "instance 1 vlan 10-29,99")
    ctx.ok(set(range(31, 40)).issubset(i2) and set(range(41, 50)).issubset(i2), "Ex. 1 : plages futures 31-39 et 41-49 dans l'instance 2")
    ctx.ok(99 in i1, "Ex. 2 : VLAN 99 dans l'instance 1")
    def prio(sw, inst):
        m = re.search(r"Bridge\s+address\s+\S+\s+priority\s+(\d+)", ctx.run(sw, f"show spanning-tree mst {inst}"))
        return int(m.group(1)) if m else -1
    ctx.ok(re.search(r"this switch for the CIST", ctx.run("SW1", "show spanning-tree mst 0")) and prio("SW1", 0) == 4096,
           "Ex. 3 : IST : SW1 root, priorité 4096")
    ctx.ok(re.search(r"this switch for MST1", ctx.run("SW1", "show spanning-tree mst 1")) and prio("SW1", 1) == 4097, "Ex. 3 : MST1 : SW1 root (4096)")
    ctx.ok(prio("SW2", 1) == 8193, "Ex. 3 : MST1 : SW2 en secours (8192)")
    ctx.ok(re.search(r"this switch for MST2", ctx.run("SW2", "show spanning-tree mst 2")) and prio("SW2", 2) == 4098, "Ex. 3 : MST2 : SW2 root (4096)")
    ctx.ok(prio("SW1", 2) == 8194, "Ex. 3 : MST2 : SW1 en secours (8192)")
    for sw in ("SW4", "SW5", "SW6"):
        inc = ctx.run(sw, "show spanning-tree inconsistentports")
        m = re.search(r"Number of inconsistent ports.*?:\s*(\d+)", inc)
        ctx.ok(m and m.group(1) == "0", f"Ex. 4 : {sw} : aucun port incohérent")
    roots6 = set(re.findall(r"^VLAN\d+\s+\d+\s+([0-9a-f.]+)", ctx.run("SW6", "show spanning-tree root"), re.M))
    ctx.ok(len(roots6) == 1, f"Ex. 4 : SW6 voit un seul root pour tous ses VLAN ({', '.join(roots6) or '—'})")
    ctx.ok(re.search(r"rapid-pvst mode", ctx.run("SW6", "show spanning-tree summary")), "C2 : SW6 toujours en rapid-pvst")
    b2 = _blocked(ctx, 2)
    ok_pred = b2 in ({"SW3 Et0/0", "SW5 Et0/0", "SW5 Et0/2"}, {"SW3 Et0/0", "SW5 Et0/1", "SW5 Et0/2"})
    ctx.ok(ok_pred, f"Ex. 5 : MST2 : ports bloqués = {sorted(b2)} (compare à ta prédiction)")
    ctx.ok(ctx.ping("PC1", "172.16.10.12") and ctx.ping("PC3", "172.16.20.14"), "Ex. 6 : PC1 ↔ PC2, PC3 ↔ PC4")
    ctx.ok(ctx.ping("PC5", "172.16.10.11") and ctx.ping("SW4", "172.16.99.105"), "Ex. 6 : PC5 ↔ PC1, SW4 ↔ SW5 (VLAN 99)")


CHECKS = [
    (1, "Région MST cohérente", l1_region),
    (1, "Root de chaque instance", l1_roots),
    (1, "Frontière de région", l1_boundary),
    (1, "Connectivité", l1_reach),
    (2, "Arbres par instance et état final", l2_trees),
    (4, "Lab chronométré : migration MST", l4_exam),
]
