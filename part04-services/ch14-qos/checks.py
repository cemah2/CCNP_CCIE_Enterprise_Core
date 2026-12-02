"""
Vérifications automatiques — Chapitre 14 (QoS)
Lancement :  python3 scripts/lab.py check part04-services/ch14-qos [--level 1|2]

Méthode : on remet à zéro les compteurs de la politique DSCP-COUNTERS de R3 (fournie),
on envoie des pings marqués depuis PC1 et PC2, puis on lit les compteurs par DSCP à l'arrivée.
ToS = DSCP × 4 : EF → 184.
"""
import re

N = 20  # pings par flux de test


def counters(out: str) -> dict[str, int]:
    """{classe: paquets} depuis show policy-map interface."""
    res = {}
    for m in re.finditer(r"Class-map: (\S+) \(match-\w+\)\s*\n\s*(\d+) packets", out):
        res[m.group(1)] = int(m.group(2))
    return res


def l1_marking(ctx):
    ctx.run("R3", "clear counters Ethernet0/0")
    ctx.run("PC1", f"ping 172.16.30.1 repeat {N} tos 184", timeout=60)          # voix du téléphone
    ctx.run("PC2", f"ping 172.16.30.1 repeat {N} tos 184", timeout=60)          # PC qui triche (EF)
    ctx.run("PC2", f"ping 172.16.99.1 repeat {N} tos 184", timeout=60)          # streaming
    c = counters(ctx.run("R3", "show policy-map interface Ethernet0/0 input"))
    ef, af2x, cs1 = c.get("M-EF", 0), c.get("M-AF2X", 0) + c.get("M-AF22", 0) + c.get("M-AF23", 0), c.get("M-CS1", 0)
    ctx.ok(N <= ef < 2 * N, f"EF reçus au siège : {ef} (attendu {N} : seulement la voix du téléphone)",
           "MARK-PHONE en entrée sur R1 e0/0 conserve EF ; MARK-PC sur e0/1 ne fait pas confiance au PC")
    ctx.ok(af2x >= N, f"Trafic PC → serveurs remarqué AF2x : {af2x} paquets",
           "classe CRITICAL-IN (ACL vers 172.16.30.0/24) : police … set-dscp-transmit af21/af22/af23")
    ctx.ok(cs1 >= N - 2, f"Trafic PC → streaming remarqué CS1 : {cs1} paquets",
           "classe SCAVENGER-IN : set dscp cs1 + police 64000")


def l1_policies(ctx):
    o = ctx.run("R1", "show policy-map interface Ethernet0/1 input")
    ctx.ok("cir 256000" in o and "pir 512000" in o, "R1 e0/1 : policer à deux débits (trTCM) sur la classe CRITICAL-IN")
    ctx.ok(re.search(r"police:\s*\n?\s*cir 64000", o) or "cir 64000" in o, "R1 e0/1 : policer 64 kb/s sur le streaming")


def l2_queuing(ctx):
    o = ctx.run("R1", "show policy-map interface Ethernet0/2 output")
    ctx.ok("WAN-SHAPER" in o and re.search(r"cir 1000000", o), "R1 e0/2 : lissage parent à 1 Mb/s (débit du contrat)",
           "policy-map WAN-SHAPER : class-default → shape average 1000000 + service-policy WAN-QUEUING")
    ctx.ok(re.search(r"Priority:\s*30\s*%", o), "LLQ : la voix a une file prioritaire (30 % du débit lissé)")
    ctx.ok("bandwidth remaining 50" in o.replace(" %", "").replace("%", "") or re.search(r"remaining\s+50", o),
           "CBWFQ : 50 % du reste pour CRITICAL")
    ctx.ok(re.search(r"(?i)random-detect|Exp-weight-constant|dscp-based", o), "WRED (dscp-based) actif sur CRITICAL")
    o2 = ctx.run("R2", "show policy-map interface Ethernet0/0 input")
    m = re.search(r"exceeded (\d+) packets", o2)
    ctx.ok(m is not None, f"Policer du FAI présent (dépassements cumulés : {m.group(1) if m else '?'})")


CHECKS = [
    (1, "Marquage et frontière de confiance (compteurs DSCP au siège)", l1_marking),
    (1, "Policers en entrée de R1", l1_policies),
    (2, "Lissage et files d'attente WAN", l2_queuing),
]
