"""
Vérifications automatiques — Chapitre 11 (BGP)
Lancement :  python3 scripts/lab.py check part03-routing/ch11-bgp [--level 1|2]
"""
import re


def established(summary: str, neighbor: str) -> bool:
    """Une session est établie quand la dernière colonne est un nombre de préfixes."""
    m = re.search(rf"^{re.escape(neighbor)}\s+4\s+\d+.*?\s(\S+)\s*$", summary, re.M | re.I)
    return bool(m and m.group(1).isdigit())


def l1_sessions(ctx):
    s = ctx.run("R1", "show bgp ipv4 unicast summary")
    ctx.ok(established(s, "10.1.2.2"), "R1 ↔ R2 : session eBGP IPv4 établie",
           "neighbor … remote-as 64501 + activate (no bgp default ipv4-unicast sur R1)")
    s = ctx.run("R4", "show bgp ipv4 unicast summary")
    ctx.ok(established(s, "10.4.5.5"), "R4 ↔ R5 : session eBGP établie")
    s = ctx.run("R3", "show bgp ipv4 unicast summary")
    ok = established(s, "10.2.3.2") and established(s, "10.3.4.4")
    ctx.ok(ok, "R3 : sessions iBGP avec R2 et R4 (maillage complet du FAI 1)",
           "sans BGP, R3 ne connaît pas les préfixes en transit")


def l1_routes(ctx):
    o = ctx.run("R5", "show ip route 172.16.10.1")
    ctx.ok('Known via "bgp 64502"' in o, "R5 : le siège NetCorp est appris en eBGP")
    o = ctx.run("R3", "show ip route 198.51.100.0")
    ctx.ok('Known via "bgp 64501"' in o and "distance 200" in o, "R3 : 198.51.100.0/24 en iBGP (AD 200)")
    o = ctx.run("R1", "show ip route 198.51.100.0")
    ctx.ok("distance 20" in o, "R1 : 198.51.100.0/24 en eBGP (AD 20)")
    ctx.ok(ctx.ping("R1", "198.51.100.1", source="Loopback1"), "Siège (172.16.10.1) → Internet (198.51.100.1)")


def l2_aggregation(ctx):
    o = ctx.run("R5", "show bgp ipv4 unicast 172.16.0.0/16")
    ctx.ok("BGP routing table entry for 172.16.0.0/16" in o, "R5 : agrégat 172.16.0.0/16 reçu")
    ctx.ok("atomic-aggregate" in o and "aggregated by 65001" in o,
           "R5 : attributs ATOMIC_AGGREGATE et AGGREGATOR (65001) présents")
    o = ctx.run("R5", "show bgp ipv4 unicast 172.16.10.0/24")
    ctx.ok("BGP routing table entry for 172.16.10.0/24" not in o, "R5 : les /24 du siège sont supprimés (summary-only)")


def l2_origins(ctx):
    o = ctx.run("R2", "show bgp ipv4 unicast 198.51.100.0/24")
    ctx.ok("Origin IGP" in o, "198.51.100.0/24 : origine IGP (instruction network)")
    o = ctx.run("R2", "show bgp ipv4 unicast 203.0.113.0/24")
    ctx.ok("Origin incomplete" in o, "203.0.113.0/24 : origine incomplete (redistribute connected)")
    o = ctx.run("R2", "show bgp ipv4 unicast 192.0.2.0/24")
    ctx.ok("BGP routing table entry for 192.0.2.0/24" in o, "192.0.2.0/24 annoncé grâce à la statique vers Null0")


def l2_ipv6(ctx):
    s = ctx.run("R1", "show bgp ipv6 unicast summary")
    ctx.ok(established(s, "2001:DB8:1:2::2"), "R1 ↔ R2 : session eBGP IPv6 établie",
           "neighbor activate sous address-family ipv6")
    o = ctx.run("R2", "show bgp ipv6 unicast 2001:DB8:16::/48")
    ctx.ok("BGP routing table entry for 2001:DB8:16::/48" in o, "R2 : agrégat IPv6 2001:db8:16::/48 reçu")
    o = ctx.run("R2", "show ipv6 route 2001:DB8:16::/48")
    ctx.ok("FE80::1" in o.upper(), "R2 : next-hop IPv6 résolu vers la link-local de R1")
    ctx.ok(ctx.ping("R1", "2001:DB8:ABCD::1", source="Loopback1"), "Siège (2001:db8:16:10::1) → Internet IPv6")


def l4_exam(ctx):
    """Lab chronométré (§14) : eBGP entre loopbacks, MD5, agrégat seul, iBGP loopbacks, IPv6 propre."""
    s1 = ctx.run("R1", "show bgp ipv4 unicast summary")
    ctx.ok(established(s1, "10.255.255.2"), "Ex. 1 : session eBGP R1 ↔ R2 entre loopbacks établie", "statiques /32, update-source Loopback0, ebgp-multihop 2 des deux côtés")
    n = ctx.run("R1", "show bgp ipv4 unicast neighbors 10.255.255.2")
    ctx.ok(re.search(r"up to 2 hops away", n), "Ex. 1 / C1 : TTL eBGP = 2 (ebgp-multihop 2, pas 255)")
    ctx.ok(re.search(r"Local host: 10\.255\.255\.1", n), "Ex. 1 : source TCP = Loopback0 (update-source)")
    ctx.ok(re.search(r"hold time is 30, keepalive interval is 10", n), "Ex. 2 : hold time négocié 30 s")
    ctx.ok("password" in ctx.run("R1", "show running-config | include neighbor 10.255.255.2 password")
           and "password" in ctx.run("R2", "show running-config | include neighbor 10.255.255.1 password"), "Ex. 2 : MD5 des deux côtés")
    ctx.ok(re.search(r"BGP router identifier 10\.255\.255\.1", s1) and "no bgp default ipv4-unicast" in ctx.run("R1", "show running-config | section router bgp"),
           "Ex. 1 : RID explicite et no bgp default ipv4-unicast sur R1")
    adv = ctx.run("R1", "show bgp ipv4 unicast neighbors 10.255.255.2 advertised-routes")
    ctx.ok("172.16.0.0/16" in adv and not re.search(r"172\.16\.\d+\.0/24", adv), "Ex. 3 : seul 172.16.0.0/16 est annoncé au FAI", "aggregate-address … summary-only + les trois network")
    r5 = ctx.run("R5", "show bgp ipv4 unicast")
    ctx.ok(re.search(r"198\.51\.100\.0.*\si\s*$", r5, re.M) and re.search(r"203\.0\.113\.0.*\si\s*$", r5, re.M), "Ex. 4 : R5 annonce ses deux préfixes avec l'origine IGP (network)")
    for r, peers in (("R2", ("10.255.255.3", "10.255.255.4")), ("R3", ("10.255.255.2", "10.255.255.4")), ("R4", ("10.255.255.2", "10.255.255.3"))):
        s = ctx.run(r, "show bgp ipv4 unicast summary")
        ctx.ok(all(established(s, p) for p in peers), f"Ex. 5 : {r} : iBGP entre loopbacks avec {' et '.join(peers)}")
    ctx.ok("next-hop-self" not in ctx.run("R4", "show running-config | include next-hop-self"), "C3 : pas de next-hop-self")
    ctx.ok(re.search(r"\*>", ctx.run("R3", "show bgp ipv4 unicast 198.51.100.0")), "Ex. 5 : R3 a un meilleur chemin vers 198.51.100.0 (next-hop résolu par OSPF)")
    s6 = ctx.run("R1", "show bgp ipv6 unicast summary")
    ctx.ok(established(s6, "2001:DB8:1:2::2"), "Ex. 6 : session IPv6 établie")
    n6 = ctx.run("R2", "show bgp ipv6 unicast neighbors 2001:DB8:1:2::1")
    ctx.ok("Address family IPv6 Unicast: advertised and received" in n6 and "Address family IPv4 Unicast: advertised and received" not in n6,
           "Ex. 6 : la session IPv6 ne porte que la famille IPv6", "no neighbor 2001:DB8:1:2::1 activate sous address-family ipv4 de R2")
    adv6 = ctx.run("R1", "show bgp ipv6 unicast neighbors 2001:DB8:1:2::2 advertised-routes")
    ctx.ok("2001:DB8:16::/48" in adv6.upper() and "/64" not in adv6, "Ex. 6 : R1 n'annonce que 2001:DB8:16::/48")
    ctx.ok(not ctx.run("R1", "show running-config | include redistribute").strip(), "C2 : aucune redistribution sur R1")
    ctx.ok(ctx.ping("R1", "198.51.100.1", source="Loopback1") and ctx.ping("R5", "172.16.10.1"), "Ex. 8 : transit IPv4 dans les deux sens")
    ctx.ok(ctx.ping("R1", "2001:DB8:ABCD::1", source="Loopback1"), "Ex. 8 : IPv6 vers le FAI")


CHECKS = [
    (1, "Sessions eBGP et iBGP", l1_sessions),
    (1, "Routes et transit", l1_routes),
    (2, "Agrégation IPv4", l2_aggregation),
    (2, "Origines et sources indirectes", l2_origins),
    (2, "MP-BGP IPv6", l2_ipv6),
    (4, "Lab chronométré : raccordement eBGP de production", l4_exam),
]
