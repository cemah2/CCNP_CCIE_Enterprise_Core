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


CHECKS = [
    (1, "Sessions eBGP et iBGP", l1_sessions),
    (1, "Routes et transit", l1_routes),
    (2, "Agrégation IPv4", l2_aggregation),
    (2, "Origines et sources indirectes", l2_origins),
    (2, "MP-BGP IPv6", l2_ipv6),
]
