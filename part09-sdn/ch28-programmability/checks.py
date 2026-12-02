"""
Vérifications automatiques — Chapitre 28 (Foundational Network Programmability Concepts)
Lancement :  python3 scripts/lab.py check part09-sdn/ch28-programmability [--level 1|2]
Les vérifications lisent l'état de R1 en CLI ; les appels d'API se lancent depuis la toolbox (dossier scripts/).
"""
import re


def l1_enable(ctx):
    ctx.ok(ctx.ping("R1", "192.168.250.10", min_rate=60), "R1 → toolbox (192.168.250.10)")
    nc = ctx.run("R1", "show netconf-yang status")
    ctx.ok(re.search(r"netconf-yang:\s*enabled", nc), "R1 : NETCONF activé (netconf-yang)")
    ctx.ok(re.search(r"netconf-yang ssh port:\s*830", nc), "R1 : NETCONF écoute sur TCP 830")
    run = ctx.run("R1", "show running-config | include ^restconf|^ip http|^username api")
    ctx.ok(re.search(r"^restconf", run, re.M), "R1 : RESTCONF activé")
    ctx.ok(re.search(r"^ip http secure-server", run, re.M) and "ip http secure-port" not in run, "R1 : serveur HTTPS sur le port 443")
    ctx.ok(re.search(r"^username api privilege 15", run, re.M), "R1 : compte api de niveau 15 (exigé par NETCONF et RESTCONF)")
    proc = ctx.run("R1", "show platform software yang-management process")
    ctx.ok(len(re.findall(r"Running", proc)) >= 3, "R1 : processus YANG (confd, nesd, nginx…) en marche",
           "les processus démarrent 1 à 2 min après netconf-yang / restconf")


def l2_api_changes(ctx):
    lo100 = ctx.run("R1", "show running-config interface Loopback100")
    ctx.ok("10.100.100.1" in lo100, "Loopback100 créée par RESTCONF (10.100.100.1/32)", "python3 scripts/restconf_loopback.py create")
    lo101 = ctx.run("R1", "show running-config interface Loopback101")
    ctx.ok("Cree par NETCONF" in lo101 and "10.101.101.1" in lo101, "Loopback101 créée par NETCONF", "python3 scripts/netconf_edit.py")
    ctx.ok(re.search(r"10\.255\.255\.2\s.*FULL", ctx.run("R1", "show ip ospf neighbor")), "R1 : voisin OSPF R2 FULL (données d'état lues par NETCONF)")


def l4_exam(ctx):
    """Lab chronométré (§14) : objets créés par les API, rien cassé."""
    lo200 = ctx.run("R1", "show running-config interface Loopback200")
    ctx.ok("10.200.200.1" in lo200 and "Exam RESTCONF" in lo200, "Ex. 1 : Loopback200 créée par RESTCONF (PUT)")
    ctx.ok("NetCorp API exam" in ctx.run("R1", "show running-config | section banner motd"), "Ex. 2 : bannière MOTD modifiée par le modèle natif")
    lo201 = ctx.run("R1", "show running-config interface Loopback201")
    ctx.ok("10.201.201.1" in lo201 and "Exam NETCONF" in lo201, "Ex. 3 : Loopback201 créée par NETCONF")
    ctx.ok(re.search(r"^ip route 192\.0\.2\.0 255\.255\.255\.0 Null0", ctx.run("R1", "show running-config | include ip route"), re.M), "Ex. 3 : route statique 192.0.2.0/24 → Null0 par NETCONF")
    ctx.ok(re.search(r"^username noapi privilege 1 ", ctx.run("R1", "show running-config | include username"), re.M), "Ex. 5 : compte noapi (privilège 1) pour le test 403")
    ctx.ok("10.100.100.1" in ctx.run("R1", "show running-config interface Loopback100") and "10.101.101.1" in ctx.run("R1", "show running-config interface Loopback101"), "C3 : Loopback100/101 intactes")
    ctx.ok(re.search(r"10\.255\.255\.2\s.*FULL", ctx.run("R1", "show ip ospf neighbor")), "Ex. 4 : voisin OSPF FULL (état à lire par <get>)")
    log = ctx.run("R1", "show logging | include DMI|RESTCONF|NETCONF")
    ctx.ok(bool(log.strip()), "Ex. 1-3 : traces des modifications par API dans le journal (DMI-5-CONFIG_I)", "les modifications API sont journalisées comme « via NETCONF/RESTCONF »")


CHECKS = [
    (1, "Activation de NETCONF et RESTCONF", l1_enable),
    (2, "Modifications faites par les API", l2_api_changes),
    (4, "Lab chronométré : automatisation par les API", l4_exam),
]
