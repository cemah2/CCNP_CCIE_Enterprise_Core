"""
Vérifications automatiques — Chapitre 29 (Introduction to Automation Tools)
Lancement :  python3 scripts/lab.py check part09-sdn/ch29-automation-tools [--level 1|2]
Niveau 1 : applets EEM sur R1. Niveau 2 : résultat des playbooks Ansible lancés depuis la toolbox.
"""
import re
import time


def l1_eem(ctx):
    pol = ctx.run("R1", "show event manager policy registered")
    for applet in ("LOOP1", "BACKUP-CONFIG", "OSPF-WATCH", "PING-TOOLBOX"):
        ctx.ok(re.search(rf"\b{applet}\b", pol), f"R1 : applet EEM {applet} enregistrée")
    ctx.ok(re.search(r"tftpserver\s+tftp://192\.168\.250\.10/", ctx.run("R1", "show event manager environment")),
           "R1 : variable d'environnement EEM tftpserver vers la toolbox")
    ctx.run("R1", "configure terminal")
    ctx.run("R1", "interface Loopback1")
    ctx.run("R1", "shutdown")
    ctx.run("R1", "end")
    time.sleep(5)
    ctx.ok(re.search(r"Loopback1\s+\S+\s+\S+\s+\S+\s+up\s+up", ctx.run("R1", "show ip interface brief | include Loopback1")),
           "R1 : LOOP1 a relancé Loopback1 après un shutdown", "event syslog pattern \"Interface Loopback1, changed state to administratively down\"")


def l2_ansible(ctx):
    for n in (1, 2, 3):
        r = f"R{n}"
        run = ctx.run(r, "show running-config | include ^ntp server|^logging host|^banner")
        ctx.ok("ntp server 192.168.250.10" in run and "logging host 192.168.250.10" in run, f"{r} : NTP et syslog vers la toolbox (03_baseline.yml)")
        ctx.ok("banner motd" in run, f"{r} : bannière MOTD (03_baseline.yml)")
        lo = ctx.run(r, "show running-config interface Loopback100")
        ctx.ok(f"10.100.{n}.1" in lo and "Gere par Ansible" in lo, f"{r} : Loopback100 10.100.{n}.1 générée par le modèle Jinja2 (04_loopbacks.yml)")


def l4_exam(ctx):
    """Lab chronométré (§14) : garde-fou EEM, bascule sur track, déploiement Ansible."""
    pol = ctx.run("R1", "show event manager policy registered")
    for applet in ("NO-OSPF-SHUT", "TOOLBOX-DOWN", "TOOLBOX-UP", "UPTIME-REPORT"):
        ctx.ok(re.search(rf"\b{applet}\b", pol), f"Ex. 1-3 : applet {applet} enregistrée sur R1")
    for applet in ("LOOP1", "BACKUP-CONFIG", "OSPF-WATCH", "PING-TOOLBOX"):
        ctx.ok(re.search(rf"\b{applet}\b", pol), f"C3 : applet {applet} toujours présente")
    ctx.ok(re.search(r"NO-OSPF-SHUT[\s\S]*?pattern \{\^?no router ospf 1\$?\} sync yes", pol), "Ex. 1 : détecteur cli synchrone sur « no router ospf 1 »")
    ctx.ok('set _exit_status "0"' in ctx.run("R1", "show running-config | section NO-OSPF-SHUT"), "Ex. 1 : la commande est bloquée (_exit_status 0)")
    ctx.ok(not re.search(r"(reload|write memory)", ctx.run("R1", "show running-config | section event manager applet (NO-OSPF|TOOLBOX|UPTIME)")), "C2 : ni reload ni write memory dans les applets")
    ctx.run("R1", "configure terminal"); ctx.run("R1", "no router ospf 1"); ctx.run("R1", "end")
    time.sleep(2)
    ctx.ok("router ospf 1" in ctx.run("R1", "show running-config | section router ospf"), "Ex. 1 : OSPF 1 toujours configuré après la tentative", "sync yes + _exit_status 0")
    ctx.ok(re.search(r"ip sla 10[\s\S]*?icmp-echo 192\.168\.250\.10", ctx.run("R1", "show running-config | section ip sla 10")), "Ex. 2 : IP SLA 10 vers la toolbox")
    trk = ctx.run("R1", "show track 10")
    ctx.ok("Reachability is Up" in trk, "Ex. 2 : track 10 Up (toolbox joignable)")
    ctx.ok(re.search(r"event track 10 state down", ctx.run("R1", "show running-config | section TOOLBOX-DOWN")) and re.search(r"event track 10 state up", ctx.run("R1", "show running-config | section TOOLBOX-UP")), "Ex. 2 : détecteurs track down/up")
    ctx.ok("192.0.2.0" not in ctx.run("R1", "show ip route static"), "Ex. 2 : pas de route de secours tant que la toolbox répond")
    out = ctx.run("R1", "event manager run UPTIME-REPORT")
    ctx.ok("R1" in out and "uptime" in out, "Ex. 3 : UPTIME-REPORT affiche nom, heure et uptime")
    for r in ("R2", "R3"):
        ctx.ok("NO-OSPF-SHUT" in ctx.run(r, "show event manager policy registered"), f"Ex. 4 : NO-OSPF-SHUT déployée sur {r} par Ansible")
        ctx.ok(re.search(r"FULL", ctx.run(r, "show ip ospf neighbor")), f"Ex. 5 : {r} a au moins un voisin FULL (audit)")


CHECKS = [
    (1, "EEM sur R1", l1_eem),
    (2, "Résultats des playbooks Ansible", l2_ansible),
    (4, "Lab chronométré : garde-fous EEM et Ansible", l4_exam),
]
