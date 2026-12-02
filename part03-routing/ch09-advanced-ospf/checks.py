"""
Vérifications automatiques — Chapitre 9 (Advanced OSPF)
Lancement :  python3 scripts/lab.py check part03-routing/ch09-advanced-ospf [--level 1|2]
"""
import re


def has_route(out: str, prefix: str) -> bool:
    return f"Routing entry for {prefix}" in out


def l1_areas(ctx):
    for r in ("R2", "R3", "R5"):
        ctx.ok("area border router" in ctx.run(r, "show ip ospf"), f"{r} est un ABR",
               "un ABR a au moins une interface active en zone 0 et une autre zone")
    n1 = ctx.run("R1", "show ip ospf neighbor")
    full = re.findall(r"^\d+\.\d+\.\d+\.\d+\s+\d+\s+FULL", n1, re.M)
    ctx.ok(len(full) == 2, f"R1 : {len(full)} voisins FULL (attendu 2 : R2 et R3, en zone 1)")
    i4 = ctx.run("R4", "show ip ospf interface brief")
    ctx.ok(not re.search(r"^\S+\s+1\s+[1-9]", i4, re.M), "R4 : toutes ses interfaces sont en zone 0 (routeur de backbone)")


def l1_routes(ctx):
    o = ctx.run("R4", "show ip route 172.17.10.1")
    ctx.ok("inter area" in o, "R4 : l'agence 1 est vue en O IA (inter-zones)")
    o = ctx.run("R6", "show ip route 172.16.30.1")
    ctx.ok("inter area" in o, "R6 : le datacenter est vu en O IA")
    o = ctx.run("R2", "show ip route 10.1.3.0 255.255.255.0")
    ctx.ok("intra area" in o, "R2 : le lien R1-R3 (zone 1) est vu en intra-zone (R2 est aussi en zone 1)")
    ctx.ok(ctx.ping("R1", "172.16.30.1", source="Loopback1"), "Agence 1 (172.17.10.1) → datacenter (172.16.30.1)")
    ctx.ok(ctx.ping("R6", "172.16.30.1", source="Loopback1"), "Agence 2 (172.18.10.1) → datacenter (172.16.30.1)")


def l2_path_selection(ctx):
    o = ctx.run("R2", "show ip route 172.17.10.0 255.255.255.0")
    ctx.ok("intra area" in o and "metric 101" in o,
           "R2 → 172.17.10.0/24 : chemin intra-zone direct (coût 101) préféré au chemin inter-zones moins cher",
           "ip ospf cost 100 sur le lien R1-R2, des deux côtés")
    o = ctx.run("R4", "show ip route 10.2.3.0 255.255.255.0")
    ctx.ok("10.2.4.2" in o and "10.3.4.3" in o, "R4 → 10.2.3.0/24 : deux chemins à coût égal (ECMP)")


def l2_summary(ctx):
    o = ctx.run("R4", "show ip route 172.17.0.0 255.255.0.0")
    ctx.ok(has_route(o, "172.17.0.0/16") and "inter area" in o, "R4 : résumé 172.17.0.0/16 reçu",
           "area 1 range 172.17.0.0 255.255.0.0 sur LES DEUX ABR (R2 et R3)")
    ctx.ok("10.3.4.3" in o and "10.2.4.2" not in o, "R4 → résumé via R3 uniquement (métrique du résumé = plus petite métrique des composants)")
    o = ctx.run("R4", "show ip route 172.17.10.0 255.255.255.0")
    ctx.ok(not has_route(o, "172.17.10.0/24"), "R4 : plus aucun /24 de l'agence 1 (supprimés par le résumé)")
    for r in ("R2", "R3"):
        o = ctx.run(r, "show ip route 172.17.0.0 255.255.0.0")
        ctx.ok("Null0" in o, f"{r} : route de rejet 172.17.0.0/16 → Null0")


def l2_filtering(ctx):
    o = ctx.run("R4", "show ip route 172.18.99.0 255.255.255.0")
    ctx.ok(not has_route(o, "172.18.99.0/24"), "R4 : le LAN MGMT de l'agence 2 reste dans la zone 2 (not-advertise)")
    o = ctx.run("R4", "show ip route 172.18.10.0 255.255.255.0")
    ctx.ok(has_route(o, "172.18.10.0/24"), "R4 : le LAN DATA de l'agence 2 est toujours annoncé")
    o = ctx.run("R6", "show ip route 172.17.0.0 255.255.0.0")
    ctx.ok(not has_route(o, "172.17.0.0/16"), "R6 : l'agence 1 est filtrée à l'entrée de la zone 2",
           "area 2 filter-list prefix PL-AREA2-IN in (ou area 0 … out) sur R5")


def l4_exam(ctx):
    """Lab chronométré (§14) : multi-zones par interface, résumés à coût fixe, filtres sur tous les ABR."""
    for r in ("R2", "R3", "R5"):
        ctx.ok("area border router" in ctx.run(r, "show ip ospf"), f"Ex. 1 : {r} est ABR")
    for r in ("R1", "R2", "R3", "R4", "R5", "R6"):
        p = ctx.run(r, "show ip protocols")
        ctx.ok("Routing on Interfaces Configured Explicitly" in p and not re.search(r"Routing for Networks:\s*\n\s+\d", p),
               f"C1 : {r} activé par interface")
    ctx.ok("Passive interface" in ctx.run("R1", "show ip ospf interface Loopback1"), "Ex. 1 : LAN de R1 passifs")
    ctx.ok(has_route(ctx.run("R2", "show ip route 172.17.10.0 255.255.255.0"), "172.17.10.0/24"), "Ex. 1 : LAN de R1 en /24 (point-to-point)")
    o = ctx.run("R4", "show ip route 172.17.0.0 255.255.0.0")
    ctx.ok(has_route(o, "172.17.0.0/16") and "10.3.4.3" in o and "10.2.4.2" in o, "Ex. 2 : R4 voit 172.17.0.0/16 par R2 ET R3 (métrique fixe → ECMP)",
           "area 1 range … cost 50 sur les deux ABR")
    ctx.ok("metric 60" in o, "Ex. 2 : métrique 60 sur R4 (10 + 50)")
    ctx.ok(not has_route(ctx.run("R4", "show ip route 172.17.10.0 255.255.255.0"), "172.17.10.0/24"), "Ex. 2 : aucun /24 de l'agence 1 dans le cœur")
    o18 = ctx.run("R4", "show ip route 172.18.10.1")
    ctx.ok(has_route(o18, "172.18.0.0/19") or has_route(o18, "172.18.0.0/16"), f"Ex. 3 : R4 voit l'agence 2 résumée ({'/19 attendu' if '172.18.0.0/19' not in o18 else '/19 ✔'})",
           "area 2 range 172.18.0.0 255.255.224.0")
    ctx.ok(has_route(o18, "172.18.0.0/19"), "Ex. 3 : le PLUS PETIT préfixe couvrant .10 et .20 est le /19")
    ctx.ok(not has_route(ctx.run("R4", "show ip route 172.18.99.0 255.255.255.0"), "172.18.99.0/24")
           and not has_route(ctx.run("R4", "show ip route 172.18.99.1"), "172.18.99.0/24"), "Ex. 3 : 172.18.99.0/24 invisible depuis le cœur")
    ctx.ok(not has_route(ctx.run("R1", "show ip route 172.16.30.0 255.255.255.0"), "172.16.30.0/24"), "Ex. 4 : R1 n'apprend pas 172.16.30.0/24")
    ctx.ok(has_route(ctx.run("R1", "show ip route 10.255.255.4 255.255.255.255"), "10.255.255.4/32"), "Ex. 4 : R1 apprend le reste (Lo0 de R4)")
    for r in ("R2", "R3"):
        ctx.ok(re.search(r"Area 1.*?Inbound filter prefix list", ctx.run(r, "show ip ospf"), re.S), f"Ex. 4 / C3 : filtre « area 1 … in » présent sur {r}",
               "le filtre doit exister sur CHAQUE ABR de la zone 1")
        ctx.ok("Null0" in ctx.run(r, "show ip route 172.17.0.0 255.255.0.0"), f"Ex. 2 : route Null0 du résumé sur {r}")
    ctx.ok(has_route(ctx.run("R6", "show ip route 172.16.30.0 255.255.255.0"), "172.16.30.0/24"), "Ex. 4 : l'agence 2 voit toujours les serveurs")
    r6 = ctx.run("R6", "show ip route 172.17.0.0 255.255.0.0")
    ctx.ok("metric 80" in r6, "Ex. 5 : métrique 80 sur R6 pour 172.17.0.0/16 (compare à ta prédiction)")
    ctx.ok(ctx.ping("R6", "172.17.10.1", source="Loopback1"), "Ex. 6 : R6 Lo1 → R1 Lo1")
    ctx.ok(not ctx.ping("R1", "172.16.30.1", source="Loopback1", min_rate=1), "Ex. 6 : R1 Lo1 → serveurs ÉCHOUE (filtré)")
    ctx.ok(ctx.ping("R6", "172.16.30.1", source="Loopback1"), "Ex. 6 : R6 → serveurs")
    for r in ("R2", "R3", "R5"):
        run = ctx.run(r, "show running-config | include access-list|distribute-list")
        ctx.ok(not run.strip(), f"C2 : {r} sans ACL ni distribute-list")


CHECKS = [
    (1, "Zones et ABR", l1_areas),
    (1, "Routes intra / inter-zones", l1_routes),
    (2, "Sélection de chemin et ECMP", l2_path_selection),
    (2, "Résumé inter-zones", l2_summary),
    (2, "Filtrage", l2_filtering),
    (4, "Lab chronométré : zones, résumés à coût fixe, filtres", l4_exam),
]
