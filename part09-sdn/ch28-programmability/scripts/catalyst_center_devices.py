#!/usr/bin/env python3
"""
Chapitre 28 — API de Catalyst Center (ex-DNA Center) : jeton puis inventaire.
Cible par défaut : le sandbox DevNet en accès libre décrit dans le livre (identifiants publiés par DevNet ;
ils peuvent changer : vérifie-les sur developer.cisco.com → Sandbox).
    DNAC_HOST=sandboxdnac.cisco.com DNAC_USER=devnetuser DNAC_PASS='…' python3 catalyst_center_devices.py
"""
import os
import sys

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
HOST = os.environ.get("DNAC_HOST", "sandboxdnac.cisco.com")
USER = os.environ.get("DNAC_USER", "devnetuser")
PASS = os.environ.get("DNAC_PASS", "")


def token() -> str:
    """POST avec authentification Basic : la réponse contient un jeton à présenter ensuite (en-tête X-Auth-Token)."""
    r = requests.post(f"https://{HOST}/dna/system/api/v1/auth/token", auth=(USER, PASS), verify=False, timeout=20)
    r.raise_for_status()
    return r.json()["Token"]


def main():
    if not PASS:
        sys.exit("Indique le mot de passe : DNAC_PASS='…' python3 catalyst_center_devices.py")
    t = token()
    r = requests.get(f"https://{HOST}/dna/intent/api/v1/network-device", headers={"X-Auth-Token": t}, verify=False, timeout=20)
    r.raise_for_status()
    print(f"{'Nom':28} {'Adresse':16} {'Plate-forme':22} {'Version':12} Joignable")
    for d in r.json()["response"]:
        print(f"{str(d.get('hostname')):28} {str(d.get('managementIpAddress')):16} {str(d.get('platformId')):22} "
              f"{str(d.get('softwareVersion')):12} {d.get('reachabilityStatus')}")


if __name__ == "__main__":
    main()
