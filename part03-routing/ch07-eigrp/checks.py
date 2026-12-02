"""
Vérifications automatiques — Chapitre 7 (EIGRP)
Lancement :  python3 scripts/lab.py check part03-routing/ch07-eigrp [--level 1|2]
Valide aussi bien en mode classique (niveau 1) qu'en mode nommé (niveau 2).
"""
import re


def neighbors(out: str) -> list[str]:
    return re.findall(r"^\s*\d+\s+(\d+\.\d+\.\d+\.\d+)\s+Et", out, re.M)


def l1_adj(ctx):
    expect = {"R1": 3, "R2": 2, "R3": 2, "R4": 4, "R5": 1}
    for r, n in expect.items():
        nb = neighbors(ctx.run(r, "show ip eigrp neighbors"))
        ctx.ok(len(nb) == n, f"{r} : {len(nb)}/{n} voisins EIGRP", "même AS, mêmes K-values, interface non passive, même sous-réseau")


def l1_dual(ctx):
    rt = ctx.run("R1", "show ip route 172.16.30.0")
    ctx.ok("10.1.2.2" in rt, "R1 → 172.16.30.0/24 : successeur via R2 (10.1.2.2)",
           "vérifie les délais : FD via R2 = 256 × (10 + 3) = 3328 en métriques classiques")
    ctx.ok("10.1.3.3" not in rt, "R1 : le chemin par R3 n'est PAS installé (pas successeur faisable)")
    topo = ctx.run("R1", "show ip eigrp topology 172.16.30.0/24")
    ctx.ok("10.1.4.4" in topo, "R1 : le chemin direct par R4 est dans la table topologique (successeur faisable)")
    ctx.ok(ctx.ping("R1", "172.17.10.1", source="Loopback1"), "R1 LAN DATA → LAN agence 172.17.10.1")
    ctx.ok(ctx.ping("R5", "172.16.30.1", source="Loopback1"), "Agence (R5, mode classique) → datacenter")


def l2_variance(ctx):
    rt = ctx.run("R1", "show ip route 172.16.30.0")
    ctx.ok("10.1.2.2" in rt and "10.1.4.4" in rt, "R1 : partage de charge INÉGAL via R2 et via le lien direct",
           "variance 2 (topology base en mode nommé)")
    ctx.ok("10.1.3.3" not in rt, "R1 : toujours pas de chemin par R3 (variance ≠ successeur faisable)")


def l2_named(ctx):
    for r in ("R1", "R2", "R3", "R4"):
        p = ctx.run(r, "show eigrp protocols")
        ctx.ok(re.search(r"VR\(NETCORP\)", p), f"{r} : EIGRP en mode nommé (instance NETCORP)",
               "router eigrp NETCORP / address-family ipv4 unicast autonomous-system 100 (ou eigrp upgrade-cli)")
    p5 = ctx.run("R5", "show ip protocols")
    ctx.ok(re.search(r'Routing Protocol is "eigrp 100"', p5), "R5 : reste en mode classique (eigrp 100)")


def l2_summary(ctx):
    r1 = ctx.run("R1", "show ip route 172.17.10.0")
    ctx.ok(re.search(r"Routing entry for 172\.17\.0\.0/16", r1), "R1 : ne connaît que le résumé 172.17.0.0/16",
           "summary-address sur les af-interface de R4 vers le cœur")
    r4 = ctx.run("R4", "show ip route 172.17.0.0 255.255.0.0")
    ctx.ok("Null0" in r4, "R4 : route de résumé vers Null0 (AD 5)")


def l4_exam(ctx):
    """Lab chronométré (§14) : R5 nommé, ECMP R2/R3, temporisateurs WAN, résumés vers l'agence."""
    ctx.ok(re.search(r"VR\(NETCORP\)", ctx.run("R5", "show eigrp protocols")), "Ex. 1 : R5 en mode nommé NETCORP")
    ctx.ok(len(neighbors(ctx.run("R5", "show ip eigrp neighbors"))) == 1, "Ex. 1 : R5 ↔ R4 adjacents")
    rt = ctx.run("R1", "show ip route 172.16.30.0")
    ctx.ok("10.1.2.2" in rt and "10.1.3.3" in rt and "10.1.4.4" not in rt, "Ex. 2 : R1 → 172.16.30.0/24 via R2 ET R3, sans le lien direct",
           "delay 1 sur le lien R3-R4, variance 1")
    metrics = re.findall(r"Route metric is (\d+)", rt)
    ctx.ok(len(metrics) == 2 and metrics[0] == metrics[1], f"Ex. 2 : coûts égaux ({', '.join(metrics) or '—'})")
    ctx.ok(re.search(r"Maximum metric variance 1\b", ctx.run("R1", "show eigrp protocols")), "Ex. 2 : variance revenue à 1")
    topo = ctx.run("R1", "show ip eigrp topology 172.16.30.0/24")
    ctx.ok("2 Successor" in topo and "10.1.4.4" in topo, "Ex. 3 : 2 successeurs, le lien direct reste successeur faisable")
    for r, intf in (("R4", "Ethernet0/3"), ("R5", "Ethernet0/0")):
        d = ctx.run(r, f"show ip eigrp interfaces detail {intf}")
        ctx.ok(re.search(r"Hello-interval is 10, Hold-time is 30", d), f"Ex. 4 : {r} {intf} Hello 10 / Hold 30")
    r5 = ctx.run("R5", "show ip route eigrp")
    ctx.ok(re.search(r"^D\s+10\.0\.0\.0/8", r5, re.M) and re.search(r"^D\s+172\.16\.0\.0/16", r5, re.M),
           "Ex. 5 : R5 reçoit 10.0.0.0/8 et 172.16.0.0/16")
    others = [l for l in r5.splitlines() if re.match(r"^D\s", l) and not re.search(r"10\.0\.0\.0/8|172\.16\.0\.0/16", l)]
    ctx.ok(not others, f"Ex. 5 : aucun autre préfixe EIGRP sur R5 ({len(others)} en trop)", "summary-address sur l'af-interface vers R5 uniquement")
    ctx.ok(re.search(r"Routing entry for 172\.17\.0\.0/16", ctx.run("R1", "show ip route 172.17.10.0")), "Ex. 5 : le cœur ne voit toujours que 172.17.0.0/16")
    for r in ("R1", "R2", "R3", "R4", "R5"):
        run = ctx.run(r, "show running-config | include ^ bandwidth|^ip route|metric weights")
        ctx.ok(not re.search(r"ip route|metric weights", run), f"C1-C3 : {r} sans statique ni metric weights")
    ctx.ok(ctx.ping("R5", "172.16.30.1", source="Loopback1") and ctx.ping("R1", "172.17.10.1", source="Loopback1"), "Connectivité agence ↔ datacenter")


CHECKS = [
    (1, "Adjacences", l1_adj),
    (1, "DUAL : successeur et successeur faisable", l1_dual),
    (2, "Variance", l2_variance),
    (2, "Mode nommé et interopérabilité", l2_named),
    (2, "Résumé", l2_summary),
    (4, "Lab chronométré : ECMP, résumés, agence en mode nommé", l4_exam),
]
