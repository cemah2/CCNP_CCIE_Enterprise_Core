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


CHECKS = [
    (1, "Région MST cohérente", l1_region),
    (1, "Root de chaque instance", l1_roots),
    (1, "Frontière de région", l1_boundary),
    (1, "Connectivité", l1_reach),
    (2, "Arbres par instance et état final", l2_trees),
]
