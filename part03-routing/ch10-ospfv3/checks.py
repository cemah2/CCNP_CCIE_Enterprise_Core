"""
Vérifications automatiques — Chapitre 10 (OSPFv3)
Lancement :  python3 scripts/lab.py check part03-routing/ch10-ospfv3 [--level 1|2]
"""
import re


def full_count(out: str) -> int:
    return len(re.findall(r"^\d+\.\d+\.\d+\.\d+\s+\d+\s+FULL", out, re.M))


def l1_ipv6(ctx):
    ctx.ok(full_count(ctx.run("R3", "show ospfv3 ipv6 neighbor")) == 2,
           "R3 : 2 voisins OSPFv3 IPv6 FULL (R2 et R4)",
           "ospfv3 1 ipv6 area <n> sur chaque interface, router-id configuré")
    ctx.ok(re.search(r"Router ID 10\.255\.255\.4", ctx.run("R4", "show ospfv3")),
           "R4 : router-id 10.255.255.4 (indispensable sur un routeur sans IPv4)")
    ctx.ok("area border router" in ctx.run("R3", "show ospfv3"), "R3 est ABR")
    r = ctx.run("R1", "show ipv6 route ospf")
    ctx.ok("FE80::2" in r.upper(), "R1 : les routes OSPFv3 ont pour next-hop la link-local FE80::2")
    r = ctx.run("R1", "show ipv6 route 2001:DB8:17:10::1")
    ctx.ok("inter area" in r, "R1 : le LAN DATA de l'agence 1 est vu en OI (inter-zones)")
    ctx.ok("No Hellos (Passive interface)" in ctx.run("R1", "show ospfv3 interface Ethernet0/1"),
           "R1 e0/1 (LAN de PC1) est passive")
    ctx.ok(ctx.ping("PC1", "2001:DB8:17:10::1"), "PC1 → agence 1 en IPv6")


def l2_tuning(ctx):
    o = ctx.run("R2", "show ospfv3 interface Ethernet0/1")
    ctx.ok("POINT_TO_POINT" in o, "R2 e0/1 : type de réseau point-to-point")
    o = ctx.run("R1", "show ipv6 route 2001:DB8:17::/48")
    ctx.ok("Routing entry for 2001:DB8:17::/48" in o, "R1 : résumé IPv6 2001:db8:17::/48 reçu",
           "area 1 range 2001:DB8:17::/48 sous address-family ipv6 de R3")
    o = ctx.run("R1", "show ipv6 route 2001:DB8:17:10::/64")
    ctx.ok("Routing entry for 2001:DB8:17:10::/64" not in o, "R1 : plus de /64 de l'agence 1 (supprimés par le résumé)")


def l2_ipv4(ctx):
    ctx.ok(full_count(ctx.run("R3", "show ospfv3 ipv4 neighbor")) == 2, "R3 : 2 voisins OSPFv3 IPv4 FULL",
           "ospfv3 1 ipv4 area <n> — l'interface doit avoir IPv6 activé (link-local suffit)")
    o = ctx.run("R1", "show ip route 172.17.0.0 255.255.0.0")
    ctx.ok('Known via "ospfv3' in o, "R1 : résumé IPv4 172.17.0.0/16 appris par OSPFv3",
           "area 1 range 172.17.0.0 255.255.0.0 sous address-family ipv4 de R3")
    ctx.ok(ctx.ping("PC1", "172.17.10.1"), "PC1 → agence 1 en IPv4 (transportée par OSPFv3)")


def l4_exam(ctx):
    """Lab chronométré (§14) : OSPFv3 deux familles, p2p sur link-local, résumés exacts."""
    for r in ("R1", "R2", "R3", "R4"):
        ctx.ok(re.search(rf"Router ID 10\.255\.255\.{r[1]}", ctx.run(r, "show ospfv3")), f"Ex. 1 : {r} router-id 10.255.255.{r[1]}")
        ctx.ok(not ctx.run(r, "show running-config | section ^router ospf ").strip(), f"C1 : {r} sans processus OSPFv2")
    ctx.ok(full_count(ctx.run("R3", "show ospfv3 ipv6 neighbor")) == 2 and full_count(ctx.run("R3", "show ospfv3 ipv4 neighbor")) == 2,
           "Ex. 1/5 : R3 : 2 voisins FULL dans chaque famille")
    ctx.ok("area border router" in ctx.run("R3", "show ospfv3"), "Ex. 1 : R3 est ABR")
    ctx.ok("No Hellos (Passive interface)" in ctx.run("R1", "show ospfv3 interface Ethernet0/1"), "Ex. 1 : R1 e0/1 passive")
    ctx.ok("Routing entry for 2001:DB8:17:10::/64" in ctx.run("R3", "show ipv6 route 2001:DB8:17:10::/64"), "Ex. 1 : LAN de R4 en /64 (vu de l'ABR)")
    o = ctx.run("R2", "show ospfv3 interface Ethernet0/1")
    ctx.ok("POINT_TO_POINT" in o, "Ex. 2 : R2-R3 en point-to-point")
    ctx.ok("unassigned" in ctx.run("R2", "show ipv6 interface brief Ethernet0/1").lower() or
           not re.search(r"2001:", ctx.run("R2", "show ipv6 interface brief Ethernet0/1"), re.I), "Ex. 2 : R2 e0/1 sans adresse globale")
    for r in ("R3", "R4"):
        o = ctx.run(r, f"show ospfv3 interface Ethernet0/0")
        ctx.ok(len(re.findall(r"Hello 5, Dead 20", o)) >= 2, f"Ex. 3 : {r} e0/0 Hello 5 / Dead 20 dans les deux familles")
    r1v6 = ctx.run("R1", "show ipv6 route 2001:DB8:17:10::1")
    ctx.ok("Routing entry for 2001:DB8:17::/58" in r1v6, "Ex. 4 : R1 voit 2001:DB8:17::/58 (plus petit préfixe)", "area 1 range 2001:DB8:17::/58 sous address-family ipv6 de R3")
    ctx.ok("FE80::2" in r1v6.upper() and "inter area" in r1v6, "Ex. 6 : next-hop FE80::2, route inter-zone (OI)")
    r1v4 = ctx.run("R1", "show ip route 172.17.10.1")
    ctx.ok("Routing entry for 172.17.0.0/19" in r1v4 and 'Known via "ospfv3' in r1v4, "Ex. 5 : R1 voit 172.17.0.0/19 par OSPFv3", "area 1 range 172.17.0.0 255.255.224.0 sous address-family ipv4 de R3")
    ctx.ok(ctx.ping("PC1", "2001:DB8:17:10::1") and ctx.ping("PC1", "172.17.10.1"), "Ex. 7 : PC1 → agence 1 en IPv6 et IPv4")


CHECKS = [
    (1, "OSPFv3 IPv6 : voisins, router-id, routes", l1_ipv6),
    (2, "Type de réseau et résumé IPv6", l2_tuning),
    (2, "Famille d'adresses IPv4", l2_ipv4),
    (4, "Lab chronométré : OSPFv3 double famille, résumés exacts", l4_exam),
]
