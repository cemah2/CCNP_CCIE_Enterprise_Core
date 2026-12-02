"""
Vérifications automatiques — Chapitre 3 (Advanced STP Tuning)
Lancement :  python3 scripts/lab.py check part02-layer2/ch03-advanced-stp [--level 1|2|3]
"""
import re

SWITCHES = ["SW1", "SW2", "SW3", "SW4", "SW5"]


def ports(out: str) -> dict:
    """{interface: (rôle, état, type)} depuis show spanning-tree vlan N."""
    res = {}
    for line in out.splitlines():
        m = re.match(r"^(\S+)\s+(Root|Desg|Altn|Back)\s+(\S+)\s+\d+\s+[\d.]+\s*(.*)$", line)
        if m:
            res[m.group(1)] = (m.group(2), m.group(3), m.group(4))
    return res


def bridge_prio(out: str) -> int:
    m = re.search(r"Bridge ID\s+Priority\s+(\d+)", out)
    return int(m.group(1)) if m else 99999


def l1_root(ctx):
    for vlan in (1, 10, 20):
        out = ctx.run("SW1", f"show spanning-tree vlan {vlan}")
        ctx.ok("This bridge is the root" in out, f"VLAN {vlan} : SW1 est root",
               f"spanning-tree vlan {vlan} root primary (ou priority)")
    p2 = bridge_prio(ctx.run("SW2", "show spanning-tree vlan 10"))
    others = [bridge_prio(ctx.run(sw, "show spanning-tree vlan 10")) for sw in ("SW3", "SW4", "SW5")]
    ctx.ok(p2 < min(others), f"VLAN 10 : SW2 est le root secondaire (priorité {p2})",
           "spanning-tree vlan 1,10,20 root secondary sur SW2")


def l1_edge(ctx):
    for sw in ("SW4", "SW5"):
        s = ctx.run(sw, "show spanning-tree summary")
        ctx.ok(re.search(r"Portfast(?: Edge)? Default\s+is enabled", s, re.I), f"{sw} : PortFast par défaut",
               "spanning-tree portfast default (ou portfast edge default)")
        ctx.ok(re.search(r"BPDU Guard Default\s+is enabled", s, re.I), f"{sw} : BPDU Guard par défaut",
               "spanning-tree portfast bpduguard default")
        r = ctx.run(sw, "show errdisable recovery")
        ctx.ok(re.search(r"bpduguard\s+Enabled", r, re.I), f"{sw} : errdisable recovery pour bpduguard",
               "errdisable recovery cause bpduguard")
    p = ports(ctx.run("SW4", "show spanning-tree vlan 10"))
    ctx.ok("Edge" in p.get("Et0/3", ("", "", ""))[2], "SW4 Et0/3 (PC1) est de type Edge")
    trunk = p.get("Et0/0", ("", "", ""))[2]
    ctx.ok("Edge" not in trunk, "SW4 Et0/0 (trunk) n'est PAS Edge",
           "portfast default ne s'applique qu'aux ports d'accès")


def l1_reach(ctx):
    ctx.ok(ctx.ping("PC1", "172.16.10.12"), "PC1 ↔ PC2 (VLAN 10)")
    ctx.ok(ctx.ping("PC3", "172.16.20.14"), "PC3 ↔ PC4 (VLAN 20)")


def l2_loadshare(ctx):
    v10 = ports(ctx.run("SW2", "show spanning-tree vlan 10"))
    v20 = ports(ctx.run("SW2", "show spanning-tree vlan 20"))
    ctx.ok(v10.get("Et0/1", ("",))[0] == "Desg", "VLAN 10 : SW2 Et0/1 designated (bloqué côté SW3)")
    ctx.ok(v20.get("Et0/1", ("",))[0] == "Altn", "VLAN 20 : SW2 Et0/1 alternate (bloqué côté SW2)",
           "coût par VLAN sur SW3 e0/0 : spanning-tree vlan 20 cost …")
    s4 = ports(ctx.run("SW4", "show spanning-tree vlan 20"))
    ctx.ok(all(s4.get(i, ("",))[0] == "Altn" for i in ("Et0/1", "Et0/2")),
           "VLAN 20 : effet en cascade, SW4 Et0/1 et Et0/2 deviennent alternate")


def l2_guards(ctx):
    for sw in ("SW2", "SW3"):
        d = ctx.run(sw, "show spanning-tree interface Ethernet0/2 detail")
        ctx.ok(re.search(r"Root guard is enabled", d, re.I), f"{sw} e0/2 : Root Guard actif",
               "spanning-tree guard root sur le port designated vers l'accès")
    for sw in ("SW4", "SW5"):
        s = ctx.run(sw, "show spanning-tree summary")
        ctx.ok(re.search(r"Loopguard Default\s+is enabled", s, re.I), f"{sw} : Loop Guard par défaut",
               "spanning-tree loopguard default")
    for sw in SWITCHES:
        inc = ctx.run(sw, "show spanning-tree inconsistentports")
        m = re.search(r"Number of inconsistent ports.*?:\s*(\d+)", inc)
        ctx.ok(m and m.group(1) == "0", f"{sw} : aucun port incohérent")


def l3_hardening(ctx):
    ctx.ok(bridge_prio(ctx.run("SW1", "show spanning-tree vlan 10")) == 10,
           "D1 : SW1 en priorité 0 (affiché 10 pour le VLAN 10)")
    ctx.ok(bridge_prio(ctx.run("SW2", "show spanning-tree vlan 10")) == 4106,
           "D1 : SW2 en priorité 4096 (affiché 4106 pour le VLAN 10)")


CHECKS = [
    (1, "Placement du root", l1_root),
    (1, "PortFast, BPDU Guard, errdisable recovery", l1_edge),
    (1, "Connectivité", l1_reach),
    (2, "Partage de charge par VLAN (coût)", l2_loadshare),
    (2, "Root Guard, Loop Guard, cohérence", l2_guards),
    (3, "Durcissement (D1)", l3_hardening),
]
