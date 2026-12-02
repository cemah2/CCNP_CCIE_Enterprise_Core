"""
Vérifications automatiques — Chapitre 31 (module Δ v1.2) : Bidir-PIM, MSDP, SSM inter-domaine
Lancement :  python3 scripts/lab.py check part10-final/ch31-delta-v12 [--level 1|2]
Les vérifications envoient des pings multicast depuis SRC1 : les récepteurs abonnés répondent en unicast.
"""
import re


def mping(ctx, group: str) -> str:
    return ctx.run("SRC1", f"ping {group} repeat 5 timeout 2", timeout=60)


def replied(out: str, host: str) -> bool:
    return bool(re.search(rf"Reply to request \d+ from {re.escape(host)}", out))


def l1_bidir(ctx):
    m = ctx.run("R2", "show ip pim rp mapping")
    ctx.ok(re.search(r"10\.255\.1\.1.*?bidir|bidir.*?10\.255\.1\.1", m, re.S | re.I), "R2 : RP 10.255.1.1 connu en mode bidir",
           "ip pim bidir-enable + ip pim rp-address 10.255.1.1 BIDIR-GROUPS bidir sur R1 ET R2")
    out = mping(ctx, "239.2.2.2")
    ctx.ok(replied(out, "172.16.10.11"), "SRC1 → 239.2.2.2 (bidir) : PC1 répond")
    mr = ctx.run("R2", "show ip mroute 239.2.2.2")
    ctx.ok(re.search(r"\(\*, 239\.2\.2\.2\).*flags: \S*B", mr), "R2 : entrée (*,G) avec le drapeau B (bidir)")
    ctx.ok("(172.16.30.50, 239.2.2.2)" not in mr, "R2 : aucun état (S,G) pour un groupe bidir")
    df = ctx.run("R1", "show ip pim interface df")
    ctx.ok("10.255.1.1" in df, "R1 : élection du DF faite pour le RP bidir")


def l2_msdp(ctx):
    pr = ctx.run("R1", "show ip msdp summary")
    ctx.ok(re.search(r"10\.255\.255\.3\s.*\bUp\b", pr), "R1 : pair MSDP 10.255.255.3 Up",
           "ip msdp peer <Lo0 de l'autre RP> connect-source Loopback0, des deux côtés")
    out = mping(ctx, "239.1.1.1")
    sa = ctx.run("R3", "show ip msdp sa-cache")
    ctx.ok(re.search(r"\(172\.16\.30\.50, 239\.1\.1\.1\)", sa), "R3 : SA (172.16.30.50, 239.1.1.1) reçue de R1")
    ctx.ok(replied(out, "172.17.10.11"), "SRC1 → 239.1.1.1 : PC2 (autre domaine) répond grâce à MSDP")
    ssm = mping(ctx, "232.1.1.1")
    ctx.ok(replied(ssm, "172.17.10.11"), "SRC1 → 232.1.1.1 (SSM) : PC2 répond, sans RP ni MSDP",
           "PC2 : ip igmp join-group 232.1.1.1 source 172.16.30.50 · R4 e0/1 : ip igmp version 3")


CHECKS = [
    (1, "Bidir-PIM dans le domaine du siège", l1_bidir),
    (2, "MSDP entre domaines et SSM", l2_msdp),
]
