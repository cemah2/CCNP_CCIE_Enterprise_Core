"""
Vérifications automatiques — Chapitre 13 (Multicast)
Lancement :  python3 scripts/lab.py check part03-routing/ch13-multicast [--level 1|2]
Les vérifications envoient des pings multicast depuis SRC1 : les récepteurs abonnés répondent en unicast.
"""
import re


def mping(ctx, group: str) -> str:
    return ctx.run("SRC1", f"ping {group} repeat 5 timeout 2", timeout=60)


def replied(out: str, host: str) -> bool:
    return bool(re.search(rf"Reply to request \d+ from {re.escape(host)}", out))


def l1_pim(ctx):
    n = ctx.run("R2", "show ip pim neighbor")
    count = len(re.findall(r"^\d+\.\d+\.\d+\.\d+\s+Ethernet", n, re.M))
    ctx.ok(count >= 3, f"R2 : {count} voisins PIM (attendu 3 : R1, R3, R4)",
           "ip multicast-routing + ip pim sparse-mode sur chaque interface")
    m = ctx.run("R4", "show ip pim rp mapping")
    ctx.ok("10.255.255.2" in m, "R4 connaît le RP 10.255.255.2")
    i = ctx.run("R4", "show ip pim interface Ethernet0/1")
    ctx.ok("172.16.10.3" in i, "R3 est DR PIM du LAN des récepteurs (vu depuis R4)",
           "ip pim dr-priority 100 sur R3 e0/2 (sinon : plus haute adresse = R4)")
    q = ctx.run("R4", "show ip igmp interface Ethernet0/1")
    ctx.ok(re.search(r"querying router is 172\.16\.10\.3", q), "R3 est querier IGMP (plus petite adresse)")


def l1_asm(ctx):
    g = ctx.run("R3", "show ip igmp groups 239.1.1.1")
    ctx.ok("239.1.1.1" in g, "R3 : abonnés IGMP au groupe 239.1.1.1")
    out = mping(ctx, "239.1.1.1")
    ctx.ok(replied(out, "172.16.10.11") and replied(out, "172.16.10.12"), "SRC1 → 239.1.1.1 : PC1 et PC2 répondent")
    ctx.ok(not replied(out, "172.16.10.13"), "PC3 (non abonné) ne répond pas")
    m = ctx.run("R3", "show ip mroute 239.1.1.1")
    ctx.ok("(172.16.30.50, 239.1.1.1)" in m, "R3 : état (S,G) créé (basculement sur le SPT)")
    sg = m.split("(172.16.30.50, 239.1.1.1)", 1)[-1]
    ctx.ok(re.search(r"Incoming interface: Ethernet0/0", sg), "R3 : le SPT arrive par R1 (e0/0), pas par le RP",
           "RPF vers la source = chemin unicast le plus court")


def l2_rp(ctx):
    m = ctx.run("R4", "show ip pim rp mapping")
    ctx.ok(re.search(r"(?i)bootstrap|BSR", m) and "10.255.255.1" in m,
           "RP appris par BSR (BSR = R1, RP candidat = R2)",
           "ip pim bsr-candidate Loopback0 (R1) + ip pim rp-candidate Loopback0 (R2)")


def l2_ssm(ctx):
    out = mping(ctx, "232.1.1.1")
    ctx.ok(replied(out, "172.16.10.12"), "SRC1 → 232.1.1.1 (SSM) : PC2 répond",
           "ip pim ssm default partout + ip igmp version 3 sur le LAN des récepteurs")
    m = ctx.run("R3", "show ip mroute 232.1.1.1")
    ctx.ok("(172.16.30.50, 232.1.1.1)" in m and "(*, 232.1.1.1)" not in m,
           "R3 : uniquement un état (S,G) pour 232.1.1.1 (pas d'arbre partagé, pas de RP)")


def l4_exam(ctx):
    """Lab chronométré (§14) : PIM-SM, RP statique 239/8, R4 DR sur l'arbre partagé, SSM."""
    for r in ("R1", "R2", "R3", "R4"):
        pi = ctx.run(r, "show ip pim interface")
        ctx.ok("v2/S" in pi and "v2/D" not in pi and "Loopback0" in pi, f"Ex. 1 / C1 : {r} PIM sparse-mode partout, loopback comprise")
        run = ctx.run(r, "show running-config | include send-rp|bsr-candidate|rp-candidate|dense-mode|ip mroute")
        ctx.ok(not run.strip(), f"C1/C2 : {r} sans dense, Auto-RP, BSR ni mroute statique")
    m = ctx.run("R4", "show ip pim rp mapping")
    ctx.ok(re.search(r"239\.0\.0\.0/8", m) and "10.255.255.2" in m and re.search(r"(?i)static", m), "Ex. 2 : RP statique 10.255.255.2 pour 239.0.0.0/8 seulement",
           "ip pim rp-address 10.255.255.2 <ACL 239.0.0.0 0.255.255.255>")
    ctx.ok("224.0.0.0/4" not in m, "Ex. 2 : pas de RP pour 224.0.0.0/4 entier")
    i4 = ctx.run("R4", "show ip igmp interface Ethernet0/1")
    ctx.ok(re.search(r"DR\) is 172\.16\.10\.4", i4), "Ex. 3 : R4 est DR du LAN", "ip pim dr-priority sur R4 e0/1 (C3)")
    ctx.ok(re.search(r"querying router is 172\.16\.10\.3", i4), "Ex. 3 : le querier reste R3 (plus basse adresse) — compare à ta prédiction")
    ctx.ok("spt-threshold infinity" in ctx.run("R4", "show running-config | include spt-threshold"), "Ex. 4 : spt-threshold infinity sur R4 (le DR/LHR)")
    out = mping(ctx, "239.1.1.1")
    ctx.ok(replied(out, "172.16.10.11") and replied(out, "172.16.10.12") and not replied(out, "172.16.10.13"), "Ex. 6 : 239.1.1.1 → PC1 et PC2, pas PC3")
    mr = ctx.run("R4", "show ip mroute 239.1.1.1")
    star = mr.split("(*, 239.1.1.1)", 1)[-1].split("(172.16.30.50", 1)[0]
    ctx.ok("(*, 239.1.1.1)" in mr and re.search(r"Incoming interface: Ethernet0/0, RPF nbr 10\.2\.4\.2", star) and "Ethernet0/1, Forward" in star,
           "Ex. 4 : R4 (*,G) : entrant e0/0 via le RP (10.2.4.2), sortie e0/1")
    sg = mr.split("(172.16.30.50, 239.1.1.1)", 1)[-1] if "(172.16.30.50, 239.1.1.1)" in mr else ""
    ctx.ok(not re.search(r"flags: \w*T", sg), "Ex. 4 : aucun SPT-bit (T) sur R4 : le flux reste sur l'arbre partagé")
    out = mping(ctx, "232.1.1.1")
    ctx.ok(replied(out, "172.16.10.12") and not replied(out, "172.16.10.11"), "Ex. 6 : 232.1.1.1 → PC2 seul (SSM)")
    ms = ctx.run("R4", "show ip mroute 232.1.1.1")
    ctx.ok("(172.16.30.50, 232.1.1.1)" in ms and "(*, 232.1.1.1)" not in ms, "Ex. 5 : R4 : (S,G) SSM seul, pas de (*,G)")
    ctx.ok("Current IGMP host version is 3" in i4 and "version is 3" in ctx.run("R3", "show ip igmp interface Ethernet0/2"), "Ex. 5 : IGMPv3 sur les deux LHR")


CHECKS = [
    (1, "PIM, RP, DR et querier", l1_pim),
    (1, "Flux ASM 239.1.1.1", l1_asm),
    (2, "RP dynamique (BSR)", l2_rp),
    (2, "SSM 232.1.1.1", l2_ssm),
    (4, "Lab chronométré : PIM-SM, RP statique, arbre partagé, SSM", l4_exam),
]
