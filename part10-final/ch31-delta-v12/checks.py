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


def l4_exam(ctx):
    """Lab chronométré (§14) : Anycast RP, bidir étendu, filtre SA, SSM sans MSDP."""
    for r in ("R1", "R3"):
        ctx.ok("10.255.0.100" in ctx.run(r, "show ip interface brief | include Loopback2"), f"Ex. 1 : {r} Loopback2 10.255.0.100")
    for r in ("R2", "R4"):
        m = ctx.run(r, "show ip pim rp mapping")
        ctx.ok(re.search(r"239\.1\.0\.0/16[\s\S]*?RP: 10\.255\.0\.100", m), f"Ex. 1 : {r} utilise le RP Anycast 10.255.0.100 pour 239.1.0.0/16")
        ctx.ok(not re.search(r"RP: 10\.255\.255\.[13] ", m), f"C1/Ex. 1 : {r} n'a plus l'ancien RP statique")
    ctx.ok("10.1.2.1" in ctx.run("R2", "show ip rpf 10.255.0.100") or "R1" in ctx.run("R2", "show ip rpf 10.255.0.100"), "Ex. 2 : R2 → RP Anycast via R1")
    ctx.ok(re.search(r"10\.3\.4\.3|R3", ctx.run("R4", "show ip rpf 10.255.0.100")), "Ex. 2 : R4 → RP Anycast via R3")
    ctx.ok(re.search(r"10\.255\.255\.3\s.*\bUp\b", ctx.run("R1", "show ip msdp summary")), "C2 : pair MSDP Lo0 ↔ Lo0 toujours Up")
    ctx.ok(replied(mping(ctx, "239.1.1.1"), "172.17.10.11"), "Ex. 2 : PC2 reçoit toujours 239.1.1.1 (ASM + Anycast RP + MSDP)")
    out = mping(ctx, "239.2.2.2")
    ctx.ok(replied(out, "172.16.10.11") and replied(out, "172.17.10.11"), "Ex. 3 : 239.2.2.2 bidir atteint PC1 et PC2")
    mr = ctx.run("R3", "show ip mroute 239.2.2.2")
    ctx.ok(re.search(r"\(\*, 239\.2\.2\.2\).*flags: \S*B", mr) and "(172.16.30.50, 239.2.2.2)" not in mr, "Ex. 3 : R3 : (*,G) bidir sans (S,G)")
    ctx.ok("Bidir" in ctx.run("R4", "show ip pim rp mapping"), "Ex. 3 : R4 connaît le RP bidir")
    ctx.ok(re.search(r"Output \(S,G\) filter: list \S+", ctx.run("R1", "show ip msdp peer 10.255.255.3")), "Ex. 4 : filtre SA en sortie sur R1")
    mping(ctx, "239.1.100.1")
    ctx.ok("239.1.100.1" not in ctx.run("R3", "show ip msdp sa-cache"), "Ex. 4 : aucune SA 239.1.100.x reçue par R3")
    ctx.ok(replied(mping(ctx, "232.1.1.1"), "172.17.10.11"), "Ex. 5 : SSM 232.1.1.1 fonctionne")
    ctx.ok("ip pim ssm default" in ctx.run("R4", "show running-config | include ssm"), "C3 : ssm default inchangé")


CHECKS = [
    (1, "Bidir-PIM dans le domaine du siège", l1_bidir),
    (2, "MSDP entre domaines et SSM", l2_msdp),
    (4, "Lab chronométré : Anycast RP, bidir, filtre SA", l4_exam),
]
