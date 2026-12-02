"""
Vérifications automatiques — Chapitre 8 (OSPF)
Lancement :  python3 scripts/lab.py check part03-routing/ch08-ospf [--level 1|2]
Rappel : après un push de la solution, `clear ip ospf process` (tous les routeurs) pour
appliquer router-id et priorités (l'élection du DR n'est pas préemptive).
"""
import re

ROUTERS = ["R1", "R2", "R3", "R4"]


def nbrs(out: str) -> list[tuple[str, str]]:
    """[(router-id, état)] depuis show ip ospf neighbor."""
    return re.findall(r"^(\d+\.\d+\.\d+\.\d+)\s+\d+\s+(\S+)", out, re.M)


def l1_adjacencies(ctx):
    n1 = nbrs(ctx.run("R1", "show ip ospf neighbor"))
    full = [r for r, s in n1 if s.startswith("FULL")]
    ctx.ok(len(full) >= 4, f"R1 : {len(full)} adjacences FULL (attendu 4 : R3, R4 et R2 ×2)",
           "même zone, même sous-réseau, mêmes timers, MTU identiques, RID uniques")
    n3 = dict(nbrs(ctx.run("R3", "show ip ospf neighbor")))
    ctx.ok(n3.get("10.255.255.4", "").startswith("2WAY"),
           "R3 ↔ R4 restent en 2WAY/DROTHER (normal : deux DROTHER ne deviennent pas adjacents)")


def l1_dr(ctx):
    i1 = ctx.run("R1", "show ip ospf interface Ethernet0/0")
    ctx.ok(re.search(r"State DR", i1), "R1 est DR du segment 10.100.0.0/24",
           "ip ospf priority 100, puis clear ip ospf process (non préemptif)")
    i2 = ctx.run("R2", "show ip ospf interface Ethernet0/0")
    ctx.ok(re.search(r"State BDR", i2), "R2 est BDR du segment")
    for r in ("R3", "R4"):
        ctx.ok(re.search(r"State DROTHER", ctx.run(r, "show ip ospf interface Ethernet0/0")),
               f"{r} est DROTHER (priorité 0)")


def l1_passive_default(ctx):
    i = ctx.run("R3", "show ip ospf interface Ethernet0/1")
    ctx.ok(re.search(r"No Hellos \(Passive interface\)", i), "R3 e0/1 (LAN) est passive mais annoncée")
    rt = ctx.run("R1", "show ip route 0.0.0.0")
    ctx.ok('Known via "ospf' in rt, "R1 : route par défaut apprise par OSPF (O*E2)",
           "R4 : route statique vers le FAI + default-information originate")
    ctx.ok(ctx.ping("PC1", "198.51.100.1"), "PC1 → Internet (198.51.100.1)")
    ctx.ok(re.search(r"Routing entry for 172\.16\.10\.0/24", ctx.run("R3", "show ip route 172.16.10.0 255.255.255.0")),
           "R3 : la Lo1 de R1 est annoncée en /24 (type point-to-point sur la loopback)",
           "ip ospf network point-to-point sur Loopback1")


def l2_types_costs(ctx):
    i = ctx.run("R1", "show ip ospf interface Ethernet0/1")
    ctx.ok(re.search(r"Network Type POINT_TO_POINT", i), "R1 e0/1 : type point-to-point (pas de DR)")
    ctx.ok(re.search(r"Hello 2, Dead 8", i), "R1 e0/1 : temporisateurs rapides Hello 2 / Dead 8")
    for r in ROUTERS:
        o = ctx.run(r, "show ip ospf")
        ctx.ok(re.search(r"Reference bandwidth unit is 100000 mbps", o), f"{r} : bande passante de référence 100 Gb/s",
               "auto-cost reference-bandwidth 100000 — sur TOUS les routeurs")
    rt = ctx.run("R1", "show ip route 172.16.20.0")
    ctx.ok("10.1.2.2" in rt and "10.100.0.2" not in rt, "R1 → LAN de R2 : uniquement par le lien direct (coût)")


CHECKS = [
    (1, "Adjacences", l1_adjacencies),
    (1, "Élection DR/BDR", l1_dr),
    (1, "Interface passive, route par défaut, loopback", l1_passive_default),
    (2, "Types de réseau, temporisateurs, coûts", l2_types_costs),
]
