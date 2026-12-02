#!/usr/bin/env python3
"""
Chapitre 28 — API de SD-WAN Manager (vManage) : session, jeton XSRF, inventaire.
Cible par défaut : ton Manager du chapitre 23 (adresse VPN 512 reçue en DHCP).
    VMANAGE=192.168.1.60 VMANAGE_USER=admin VMANAGE_PASS='NetCorp123!' python3 sdwan_manager_devices.py
"""
import os

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
BASE = f"https://{os.environ.get('VMANAGE', '192.168.1.60')}"
USER = os.environ.get("VMANAGE_USER", "admin")
PASS = os.environ.get("VMANAGE_PASS", "NetCorp123!")


def main():
    s = requests.Session()
    s.verify = False
    # 1. Authentification par formulaire : le Manager renvoie un cookie de session JSESSIONID
    r = s.post(f"{BASE}/j_security_check", data={"j_username": USER, "j_password": PASS}, timeout=20)
    if r.status_code != 200 or "<html" in r.text.lower():
        raise SystemExit("Échec de l'authentification (identifiants ? adresse ?)")
    # 2. Jeton anti-CSRF, exigé pour les requêtes qui modifient (POST, PUT, DELETE)
    s.headers["X-XSRF-TOKEN"] = s.get(f"{BASE}/dataservice/client/token", timeout=20).text
    # 3. Inventaire
    devices = s.get(f"{BASE}/dataservice/device", timeout=20).json()["data"]
    print(f"{'Nom':14} {'Type':10} {'system-ip':14} {'Site':6} {'Version':10} État")
    for d in devices:
        print(f"{d.get('host-name', ''):14} {d.get('device-type', ''):10} {d.get('system-ip', ''):14} "
              f"{str(d.get('site-id', '')):6} {d.get('version', ''):10} {d.get('reachability', '')}")
    s.get(f"{BASE}/logout", timeout=10)


if __name__ == "__main__":
    main()
