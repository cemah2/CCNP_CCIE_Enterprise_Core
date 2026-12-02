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


def l4_exam(ctx):
    """Lab chronométré (§14) : placement, orientation et protection du spanning tree."""
    for vlan in (1, 10, 20):
        ctx.ok("This bridge is the root" in ctx.run("SW1", f"show spanning-tree vlan {vlan}"), f"Ex. 1 : SW1 root du VLAN {vlan}")
    ctx.ok(bridge_prio(ctx.run("SW2", "show spanning-tree vlan 10")) == 28672 + 10, "Ex. 1 : SW2 root secondaire (28672)")
    p5v10 = ports(ctx.run("SW5", "show spanning-tree vlan 10"))
    ctx.ok(p5v10.get("Et0/1", ("",))[0] == "Root", "Ex. 2 : VLAN 10 : root port de SW5 = Et0/1",
           "augmenter le coût de SW5 e0/0 pour le VLAN 10 (le baisser sur e0/1 ne suffit jamais)")
    run5 = ctx.run("SW5", "show running-config | include spanning-tree")
    ctx.ok(len(re.findall(r"spanning-tree vlan \d+ cost", run5)) == 1 and "port-priority" not in run5,
           "C2 : une seule commande de coût sur SW5, aucune priorité de port")
    p5v20 = ports(ctx.run("SW5", "show spanning-tree vlan 20"))
    ctx.ok(p5v20.get("Et0/0", ("",))[0] == "Root", "Ex. 3 : VLAN 20 : root port de SW5 toujours Et0/0")
    v20sw4 = ctx.run("SW4", "show spanning-tree vlan 20")
    ctx.ok(re.search(r"^Et0/2\s+\S+\s+\S+\s+\d+\s+64\.\d", v20sw4, re.M), "Ex. 3 : SW4 Et0/2 priorité de port 64 pour le VLAN 20",
           "spanning-tree vlan 20 port-priority 64 sur SW4 (l'émetteur), pas sur SW5")
    ctx.ok("port-priority" not in run5, "Ex. 3 : aucune priorité de port sur SW5 (ce serait sans effet)")
    for sw in ("SW4", "SW5"):
        s = ctx.run(sw, "show spanning-tree summary")
        ctx.ok(re.search(r"Portfast(?: Edge)? Default\s+is enabled", s, re.I) and re.search(r"BPDU Guard Default\s+is enabled", s, re.I),
               f"Ex. 4 : {sw} PortFast + BPDU Guard par défaut")
        ctx.ok(re.search(r"Loopguard Default\s+is enabled", s, re.I), f"Ex. 6 : {sw} Loop Guard par défaut")
        r = ctx.run(sw, "show errdisable recovery")
        ctx.ok(re.search(r"bpduguard\s+Enabled", r, re.I) and re.search(r"Timer interval:\s*60 seconds", r),
               f"Ex. 4 : {sw} récupération bpduguard, intervalle 60 s")
        ctx.ok("bpdufilter" not in ctx.run(sw, "show running-config | include bpdufilter"), f"C3 : {sw} sans bpdufilter")
    for sw in ("SW2", "SW3"):
        d = ctx.run(sw, "show spanning-tree interface Ethernet0/2 detail")
        ctx.ok(re.search(r"Root guard is enabled", d, re.I), f"Ex. 5 : {sw} e0/2 Root Guard")
    for sw in SWITCHES:
        inc = ctx.run(sw, "show spanning-tree inconsistentports")
        m = re.search(r"Number of inconsistent ports.*?:\s*(\d+)", inc)
        ctx.ok(m and m.group(1) == "0", f"Ex. 7 : {sw} : aucun port incohérent après nettoyage")
    ctx.ok("priority 0" not in ctx.run("SW4", "show running-config | include spanning-tree vlan"), "Ex. 7 : la priorité 0 de SW4 a été retirée")
    ctx.ok(ctx.ping("PC1", "172.16.10.12") and ctx.ping("PC3", "172.16.20.14"), "Connectivité PC1 ↔ PC2, PC3 ↔ PC4")


CHECKS = [
    (1, "Placement du root", l1_root),
    (1, "PortFast, BPDU Guard, errdisable recovery", l1_edge),
    (1, "Connectivité", l1_reach),
    (2, "Partage de charge par VLAN (coût)", l2_loadshare),
    (2, "Root Guard, Loop Guard, cohérence", l2_guards),
    (3, "Durcissement (D1)", l3_hardening),
    (4, "Lab chronométré : placer, orienter, protéger", l4_exam),
]
