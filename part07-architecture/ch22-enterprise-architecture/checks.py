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


def l4_exam(ctx):
    """Lab chronométré (§14) : bloc A migré en accès routé, zone 2 résumée, BFD."""
    for sw, ips in (("SW3", ("10.101.103.103", "10.102.103.103")), ("SW4", ("10.101.104.104", "10.102.104.104"))):
        b = ctx.run(sw, "show ip interface brief")
        ctx.ok(all(ip in b for ip in ips), f"Ex. 1 : {sw} uplinks routés {ips[0]} / {ips[1]}", "no switchport puis ip address")
        n = ctx.run(sw, "show ip ospf neighbor")
        ctx.ok(len(re.findall(r"FULL", n)) == 2, f"Ex. 3 : {sw} : 2 voisins OSPF FULL (SW1 et SW2)")
        stp = ctx.run(sw, "show spanning-tree")
        ctx.ok("BLK" not in stp and "Altn" not in stp, f"Ex. 4 / C2 : {sw} : aucun port bloqué par STP")
        bfd = ctx.run(sw, "show bfd neighbors")
        ctx.ok(len(re.findall(r"\bUp\s+Up\b", bfd)) == 2, f"Ex. 5 : {sw} : 2 sessions BFD Up")
    ctx.ok("172.16.11.254" in ctx.run("SW4", "show ip interface brief Vlan10"), "Ex. 2 : SW4 SVI 10 = 172.16.11.254")
    ctx.ok("172.16.11.12" in ctx.run("PC2", "show ip interface brief"), "Ex. 2 : PC2 = 172.16.11.12")
    for sw in ("SW1", "SW2"):
        ctx.ok("area border router" in ctx.run(sw, "show ip ospf"), f"Ex. 3 : {sw} est ABR (zones 0 et 2)")
        ctx.ok(not ctx.run(sw, "show standby brief | include Vl").strip(), f"Ex. 4 : plus de HSRP sur {sw}")
        ctx.ok("10.101.102" in ctx.run(sw, "show ip interface brief Ethernet0/1"), f"Ex. 1 : {sw} lien inter-distribution routé")
    r1 = ctx.run("R1", "show ip route ospf")
    ctx.ok("172.16.10.0/23" in r1 and "172.16.10.0/24" not in r1 and "172.16.11.0/24" not in r1, "Ex. 3 : R1 ne voit que 172.16.10.0/23 pour le bloc A",
           "area 2 range 172.16.10.0 255.255.254.0 sur SW1 ET SW2")
    r3 = ctx.run("SW3", "show ip route 198.51.100.1")
    ctx.ok(r3.count("traffic share count") == 2, "Ex. 6a : SW3 a 2 chemins ECMP vers le cœur")
    for sw in ("SW1", "SW2", "SW3", "SW4"):
        ctx.ok(not re.search(r"^ip route ", ctx.run(sw, "show running-config | include ^ip route"), re.M), f"C1 : {sw} sans route statique")
    ctx.ok("172.16.112.0/23" in r1, "C3 : le bloc B est intact")
    ctx.ok(ctx.ping("PC1", "198.51.100.1") and ctx.ping("PC2", "198.51.100.1"), "Ex. 7 : PC1 et PC2 → cœur")
    ctx.ok(ctx.ping("PC1", "172.16.11.12") and ctx.ping("PC1", "172.16.112.11"), "Ex. 7 : PC1 → PC2 et PC1 → PC3")


CHECKS = [
    (1, "Bloc A : STP, HSRP et OSPF du cœur", l1_block_a),
    (2, "Bloc B : accès routé, résumé, ECMP et BFD", l2_block_b),
    (2, "Haute disponibilité : suivi, timers, chemins bloqués, NSF", l2_ha),
    (4, "Lab chronométré : migration du bloc A en accès routé", l4_exam),
]
