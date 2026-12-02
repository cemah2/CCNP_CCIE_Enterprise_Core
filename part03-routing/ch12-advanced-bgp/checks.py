"""
Vérifications automatiques — Chapitre 12 (Advanced BGP)
Lancement :  python3 scripts/lab.py check part03-routing/ch12-advanced-bgp [--level 1|2]
Après une modification de politique : clear bgp ipv4 unicast * soft (sur R1 et R2).
"""
import re


def established(summary: str, neighbor: str) -> bool:
    m = re.search(rf"^{re.escape(neighbor)}\s+4\s+\d+.*?\s(\S+)\s*$", summary, re.M)
    return bool(m and m.group(1).isdigit())


def entry(out: str, prefix: str) -> bool:
    return f"BGP routing table entry for {prefix}" in out


def l1_multihoming(ctx):
    s1 = ctx.run("R1", "show bgp ipv4 unicast summary")
    s2 = ctx.run("R2", "show bgp ipv4 unicast summary")
    ctx.ok(established(s1, "10.1.2.2") and established(s2, "10.1.2.1"), "R1 ↔ R2 : session iBGP établie")
    ctx.ok(established(s1, "10.1.3.3"), "R1 ↔ FAI 1 : session eBGP établie")
    ctx.ok(established(s2, "10.2.4.4"), "R2 ↔ FAI 2 : session eBGP établie")
    o = ctx.run("R2", "show bgp ipv4 unicast 192.0.2.0/24")
    ctx.ok("10.1.2.1" in o and "inaccessible" not in o,
           "R2 : les routes reçues de R1 ont R1 pour next-hop (joignable)",
           "neighbor 10.1.2.2 next-hop-self sur R1 (et l'inverse sur R2)")
    ctx.ok(ctx.ping("R1", "198.51.100.1", source="Loopback1"), "Siège (172.16.10.1) → Internet")
    ctx.ok(ctx.ping("R2", "198.51.100.1", source="Loopback1"), "Siège (172.16.20.1) → Internet")


def l1_no_transit(ctx):
    o = ctx.run("R3", "show bgp ipv4 unicast neighbors 10.1.3.1 routes")
    ctx.ok("100.64.4.0" not in o, "FAI 1 ne reçoit pas de NetCorp les réseaux du FAI 2 (pas de transit)",
           "ip as-path access-list 1 permit ^$ + neighbor … filter-list 1 out")
    ctx.ok("172.16.0.0" in o and "172.16.10.0" in o and "172.16.20.0" not in o,
           "FAI 1 reçoit 172.16.0.0/16 et 172.16.10.0/24, mais pas 172.16.20.0/24")
    o = ctx.run("R4", "show bgp ipv4 unicast neighbors 10.2.4.2 routes")
    ctx.ok("192.0.2.0" not in o and "172.16.20.0" in o and "172.16.10.0" not in o,
           "FAI 2 reçoit 172.16.0.0/16 et 172.16.20.0/24 uniquement")


def l2_outbound(ctx):
    o = ctx.run("R2", "show bgp ipv4 unicast 198.51.100.0/24 bestpath")
    ctx.ok("localpref 200" in o, "R2 : sortie Internet par R1 / FAI 1 (local preference 200)",
           "route-map ISP1-IN sur R1 : set local-preference 200")
    o = ctx.run("R2", "show ip route 100.64.4.0")
    ctx.ok("10.2.4.4" in o, "R2 : les réseaux d'origine FAI 2 restent joints en direct (AS_PATH _64502$ → LP 50)")
    o = ctx.run("R1", "show bgp ipv4 unicast 192.0.2.0/24")
    ctx.ok("localpref 300" in o and "64501:100" in o, "R1 : réseau propre au FAI 1 reconnu par sa communauté (LP 300)",
           "ip community-list standard CL-ISP1-OWN permit 64501:100")


def l2_inbound(ctx):
    o = ctx.run("R5", "show ip route 172.16.0.0 255.255.0.0")
    ctx.ok("10.3.5.3" in o and "10.4.5.4" not in o, "Internet → 172.16.0.0/16 par le FAI 1 (AS_PATH rallongé vers le FAI 2)")
    o = ctx.run("R5", "show bgp ipv4 unicast 172.16.0.0/16")
    ctx.ok("64502 65001 65001 65001" in o, "R5 : prepend visible sur le chemin via le FAI 2")
    o = ctx.run("R5", "show ip route 172.16.20.1")
    ctx.ok("10.4.5.4" in o, "Internet → LAN de R2 (172.16.20.0/24) par le FAI 2 : le plus long préfixe l'emporte")


def l2_communities(ctx):
    o = ctx.run("R3", "show bgp ipv4 unicast 172.16.30.0/24")
    ctx.ok(entry(o, "172.16.30.0/24") and "no-export" in o, "FAI 1 reçoit 172.16.30.0/24 avec NO_EXPORT",
           "route-map ISP1-OUT : set community no-export + neighbor … send-community")
    o = ctx.run("R5", "show bgp ipv4 unicast 172.16.30.0/24")
    ctx.ok(not entry(o, "172.16.30.0/24"), "Internet ne voit pas 172.16.30.0/24")


def l4_exam(ctx):
    """Lab chronométré (§14) : inversion de politique, FAI 2 principal."""
    o = ctx.run("R1", "show bgp ipv4 unicast 198.51.100.0/24 bestpath")
    ctx.ok("10.1.2.2" in o and "localpref 200" in o and "internal" in o, "Ex. 1 : R1 sort vers Internet par R2 / FAI 2 (LP 200, iBGP)",
           "ISP2-IN set local-preference 200 sur R2, ISP1-IN séquence 30 à 100")
    ctx.ok("10.2.4.4" in ctx.run("R2", "show bgp ipv4 unicast 198.51.100.0/24 bestpath"), "Ex. 1 : R2 sort en direct par le FAI 2")
    o = ctx.run("R1", "show bgp ipv4 unicast 192.0.2.0/24 bestpath")
    ctx.ok("10.1.3.3" in o and "localpref 300" in o, "Ex. 1 / C3 : réseau propre au FAI 1 toujours en direct, LP 300")
    o5 = ctx.run("R5", "show bgp ipv4 unicast 172.16.0.0/16")
    ctx.ok(re.search(r"64501 65001 65001 65001", o5) and "10.4.5.4" in ctx.run("R5", "show ip route 172.16.0.0 255.255.0.0"),
           "Ex. 2 : R5 → 172.16.0.0/16 par le FAI 2 ; prepend vu côté FAI 1")
    ctx.ok(not re.search(r"64502 65001 65001", o5), "Ex. 2 : plus de prepend côté FAI 2")
    ctx.ok("10.4.5.4" in ctx.run("R5", "show ip route 172.16.10.1"), "Ex. 2 : R5 → DATA (172.16.10.0/24) par le FAI 2")
    r4 = ctx.run("R4", "show bgp ipv4 unicast neighbors 10.2.4.2 routes")
    ctx.ok("172.16.10.0" in r4 and "172.16.20.0" in r4 and "172.16.30.0" not in r4 and "192.0.2.0" not in r4,
           "Ex. 2/3/4 : FAI 2 reçoit /16, DATA, VOICE ; ni SERVERS ni les routes du FAI 1")
    r3 = ctx.run("R3", "show bgp ipv4 unicast neighbors 10.1.3.1 routes")
    ctx.ok("172.16.10.0" in r3 and "172.16.30.0" in r3 and "172.16.20.0" not in r3 and "100.64.4.0" not in r3,
           "Ex. 3/4 : FAI 1 reçoit /16, DATA, SERVERS ; ni VOICE ni les routes du FAI 2")
    ctx.ok("no-export" in ctx.run("R3", "show bgp ipv4 unicast 172.16.30.0/24") and not entry(ctx.run("R5", "show bgp ipv4 unicast 172.16.30.0/24"), "172.16.30.0/24"),
           "Ex. 3 : SERVERS toujours NO_EXPORT, invisible d'Internet")
    for r in ("R1", "R2"):
        run = ctx.run(r, "show running-config | section router bgp")
        ctx.ok("weight" not in run, f"C2 : pas de weight sur {r}")
        ctx.ok("route-map ISP" in ctx.run(r, "show running-config | include ^route-map ISP"), f"C1 : route-maps ISPx conservées sur {r}")
    ctx.ok(ctx.ping("R1", "198.51.100.1", source="Loopback1") and ctx.ping("R5", "172.16.10.1"), "Connectivité dans les deux sens")


CHECKS = [
    (1, "Multihoming et iBGP", l1_multihoming),
    (1, "Pas de transit, annonces filtrées", l1_no_transit),
    (2, "Trafic sortant : local preference, AS_PATH, communautés", l2_outbound),
    (2, "Trafic entrant : prepend et plus long préfixe", l2_inbound),
    (2, "Communauté NO_EXPORT", l2_communities),
    (4, "Lab chronométré : FAI 2 principal", l4_exam),
]
