#!/usr/bin/env python3
"""
Chapitre 28 — Lire l'état d'un routeur avec RESTCONF (GET).
    python3 restconf_get.py                 # nom d'hôte + interfaces (modèle ietf-interfaces)
    python3 restconf_get.py --raw <chemin>  # n'importe quel chemin, ex. Cisco-IOS-XE-native:native/hostname
"""
import json
import sys

import requests

from common import HEADERS, PASS, RESTCONF, USER, VERIFY_TLS, quiet_tls_warnings


def get(path: str) -> dict:
    r = requests.get(f"{RESTCONF}/data/{path}", auth=(USER, PASS), headers=HEADERS, verify=VERIFY_TLS, timeout=15)
    print(f"GET {r.url} → HTTP {r.status_code}", file=sys.stderr)
    r.raise_for_status()
    return r.json() if r.text else {}


def main():
    quiet_tls_warnings()
    if len(sys.argv) > 2 and sys.argv[1] == "--raw":
        print(json.dumps(get(sys.argv[2]), indent=2))
        return
    host = get("Cisco-IOS-XE-native:native/hostname")
    print(f"Nom d'hôte : {host.get('Cisco-IOS-XE-native:hostname')}")
    data = get("ietf-interfaces:interfaces")
    print(f"{'Interface':22} {'Activée':8} {'Adresse IPv4':30} Description")
    for itf in data.get("ietf-interfaces:interfaces", {}).get("interface", []):
        addrs = itf.get("ietf-ip:ipv4", {}).get("address", [])
        ip = f"{addrs[0]['ip']}/{addrs[0].get('netmask', '')}" if addrs else "—"
        print(f"{itf['name']:22} {str(itf.get('enabled')):8} {ip:30} {itf.get('description', '')}")


if __name__ == "__main__":
    main()
