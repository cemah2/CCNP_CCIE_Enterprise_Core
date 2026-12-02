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


CHECKS = [
    (1, "Activation de NETCONF et RESTCONF", l1_enable),
    (2, "Modifications faites par les API", l2_api_changes),
]
