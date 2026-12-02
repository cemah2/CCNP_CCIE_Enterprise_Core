"""
Vérifications automatiques — Chapitre 22 (Enterprise Network Architecture)
Lancement :  python3 scripts/lab.py check part07-architecture/ch22-enterprise-architecture [--level 1|2]
"""
import re


def l1_block_a(ctx):
    for sw, vlan in (("SW1", 10), ("SW2", 20)):
        stp = ctx.run(sw, f"show spanning-tree vlan {vlan}")
        ctx.ok("This bridge is the root" in stp, f"{sw} : racine STP du VLAN {vlan}",
               f"spanning-tree vlan {vlan} priority 24576 sur {sw} (et 28672 sur l'autre distribution)")
        hs = ctx.run(sw, "show standby brief")
        ctx.ok(re.search(rf"Vl{vlan}\s+{vlan}\s+110\s+P\s+Active", hs), f"{sw} : HSRP actif du VLAN {vlan} (priorité 110, préemption)",
               "racine STP et HSRP actif doivent être sur le même switch de distribution")
    ctx.ok(re.search(r"Vl10\s+10\s+100\s+P\s+Standby", ctx.run("SW2", "show standby brief")), "SW2 : HSRP standby du VLAN 10")
    nb = ctx.run("R1", "show ip ospf neighbor")
    ctx.ok(len(re.findall(r"\bFULL\b", nb)) >= 4, "R1 : 4 voisins OSPF FULL (SW1, SW2, R2, R3)")
    for pc in ("PC1", "PC2"):
        ctx.ok(ctx.ping(pc, "198.51.100.1"), f"{pc} → services du cœur (198.51.100.1) via la passerelle virtuelle")


def l2_block_b(ctx):
    rt = ctx.run("R1", "show ip route ospf")
    ctx.ok("172.16.112.0/23" in rt and "172.16.112.0/24" not in rt, "R1 : le bloc B n'annonce que le résumé 172.16.112.0/23",
           "area 1 range 172.16.112.0 255.255.254.0 sur R2 ET R3 (les deux ABR)")
    r5 = ctx.run("SW5", "show ip route 198.51.100.1")
    ctx.ok("10.2.105.2" in r5 and "10.3.105.3" in r5, "SW5 : deux chemins à coût égal vers le cœur (ECMP)",
           "OSPF point-to-point sur les deux liens routés, coûts identiques")
    bfd = ctx.run("R1", "show bfd neighbors")
    for ip in ("10.1.2.2", "10.1.3.3"):
        ctx.ok(re.search(rf"{re.escape(ip)}\s.*\bUp\b", bfd), f"R1 : session BFD Up avec {ip}", "bfd interval 100 min_rx 100 multiplier 3 + ip ospf bfd des deux côtés")
    ctx.ok(ctx.ping("PC3", "198.51.100.1"), "PC3 (accès routé) → services du cœur")
    ctx.ok(ctx.ping("PC1", "172.16.112.11"), "PC1 (bloc A) → PC3 (bloc B)")


def l2_ha(ctx):
    s = ctx.run("SW1", "show standby Vlan10")
    ctx.ok("Track object 1" in s, "SW1 : HSRP du VLAN 10 suit l'uplink (track 1)", "track 1 interface Ethernet0/0 line-protocol + standby 10 track 1 decrement 20")
    ctx.ok(re.search(r"Hello time 250 msec", s), "SW1 : timers HSRP du VLAN 10 en millisecondes (250/750)")
    stp = ctx.run("SW3", "show spanning-tree vlan 10")
    ctx.ok(re.search(r"Et0/0\s+Root\s+FWD", stp), "SW3 : port racine du VLAN 10 vers SW1 (Et0/0)")
    ctx.ok(re.search(r"Et0/1\s+Altn\s+BLK", stp), "SW3 : uplink vers SW2 bloqué pour le VLAN 10 (le prix de l'accès L2)")
    ctx.ok("IETF NSF helper support enabled" in ctx.run("R1", "show ip ospf"), "R1 : assistant Graceful Restart (helper IETF) actif")


CHECKS = [
    (1, "Bloc A : STP, HSRP et OSPF du cœur", l1_block_a),
    (2, "Bloc B : accès routé, résumé, ECMP et BFD", l2_block_b),
    (2, "Haute disponibilité : suivi, timers, chemins bloqués, NSF", l2_ha),
]
