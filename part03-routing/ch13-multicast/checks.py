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


CHECKS = [
    (1, "PIM, RP, DR et querier", l1_pim),
    (1, "Flux ASM 239.1.1.1", l1_asm),
    (2, "RP dynamique (BSR)", l2_rp),
    (2, "SSM 232.1.1.1", l2_ssm),
]
