"""
Vérifications automatiques — Chapitre 6 (IP Routing Essentials)
Lancement :  python3 scripts/lab.py check part03-routing/ch06-routing-essentials [--level 1|2]
Les contrôles de niveau 1 restent valides après le niveau 2 (OSPF + statiques flottantes).
"""
import re


def l1_reach(ctx):
    ctx.ok(ctx.ping("R1", "198.51.100.1", source="Loopback1"), "R1 LAN DATA → 198.51.100.1",
           "chaque saut a-t-il une route aller ET une route retour ?")
    ctx.ok(ctx.ping("R1", "203.0.113.1", source="Loopback2"), "R1 LAN VOICE → 203.0.113.1")
    ctx.ok(ctx.ping("R1", "2001:DB8:FFFF::5", source="Loopback0"), "R1 → R5 en IPv6 (statiques IPv6)",
           "ipv6 route ::/0 Ethernet0/0 FE80::2 : l'interface est OBLIGATOIRE avec une link-local")


def l1_static_types(ctx):
    out = ctx.run("R2", "show ip route 172.16.0.0 255.255.0.0")
    ctx.ok("Null0" in out, "R2 : 172.16.0.0/16 vers Null0 (anti-boucle)", "ip route 172.16.0.0 255.255.0.0 Null0")
    run = ctx.run("R1", "show running-config | include ^ip route")
    m = re.search(r"^ip route 0\.0\.0\.0 0\.0\.0\.0 Ethernet0/1 10\.1\.102\.2 (\d+)", run, re.M)
    ctx.ok(m and int(m.group(1)) >= 200, "R1 : route par défaut flottante, complète, par le lien de secours (AD ≥ 200)",
           "ip route 0.0.0.0 0.0.0.0 Ethernet0/1 10.1.102.2 <AD>")
    v6 = ctx.run("R1", "show ipv6 route ::/0")
    ctx.ok(re.search(r"FE80::2, Ethernet0/0", v6, re.I), "R1 : route IPv6 par défaut vers FE80::2 via Ethernet0/0")


def l2_ecmp_ad(ctx):
    out = ctx.run("R2", "show ip route 10.255.255.4")
    ctx.ok("10.2.4.4" in out and "10.2.3.3" in out, "R2 : 2 chemins (ECMP) vers 10.255.255.4",
           "deux routes statiques de même AD vers deux next-hops")
    nb = ctx.run("R2", "show ip ospf neighbor")
    ctx.ok(len(re.findall(r"FULL", nb)) >= 3, "R2 : au moins 3 voisins OSPF FULL")
    r = ctx.run("R2", "show ip route 172.16.10.0")
    ctx.ok('Known via "ospf' in r, "R2 : 172.16.10.0/24 appris par OSPF (les statiques sont devenues des secours)",
           "relève l'AD des statiques au-dessus de 110")


def l2_pbr(ctx):
    voice = ctx.trace("R1", "198.51.100.1", source="Loopback2")
    data = ctx.trace("R1", "198.51.100.1", source="Loopback1")
    ctx.ok("10.2.3.3" in voice, f"PBR : la voix (source 172.16.20.1) passe par R3 {voice}",
           "route-map + ip policy route-map en ENTRÉE sur R2 e0/0")
    ctx.ok("10.2.3.3" not in data, f"PBR : les données (source 172.16.10.1) suivent la RIB {data}")
    r = ctx.run("R2", "show ip route 198.51.100.1")
    ctx.ok("10.2.4.4" in r, "R2 : la RIB n'est PAS modifiée par PBR (next-hop 10.2.4.4)")


def l2_vrf(ctx):
    ctx.ok(ctx.ping("R1", "10.255.255.2", vrf="MGMT", source="Loopback99"), "VRF MGMT : R1 Lo99 → R2 Lo99",
           "vrf forwarding AVANT ip address ; route statique dans la VRF")
    r = ctx.run("R1", "show ip route vrf MGMT")
    ctx.ok(re.search(r"10\.1\.2\.0/24 is directly connected, Ethernet0/2", r),
           "VRF MGMT : 10.1.2.0/24 connecté sur e0/2, alors que le même réseau existe dans la table globale")


CHECKS = [
    (1, "Connectivité IPv4 / IPv6", l1_reach),
    (1, "Types de routes statiques", l1_static_types),
    (2, "ECMP et distance administrative", l2_ecmp_ad),
    (2, "Policy-based routing", l2_pbr),
    (2, "VRF", l2_vrf),
]
