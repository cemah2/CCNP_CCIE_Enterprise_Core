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


CHECKS = [
    (1, "EEM sur R1", l1_eem),
    (2, "Résultats des playbooks Ansible", l2_ansible),
]
