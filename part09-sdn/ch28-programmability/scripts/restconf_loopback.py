#!/usr/bin/env python3
"""
Chapitre 28 — Créer, modifier puis supprimer une interface avec RESTCONF (PUT, PATCH, DELETE).
    python3 restconf_loopback.py create   # Loopback100 10.100.100.1/32
    python3 restconf_loopback.py patch    # change seulement la description
    python3 restconf_loopback.py delete
"""
import sys

import requests

from common import HEADERS, PASS, RESTCONF, USER, VERIFY_TLS, quiet_tls_warnings

NAME = "Loopback100"
URL = f"{RESTCONF}/data/ietf-interfaces:interfaces/interface={NAME}"
BODY = {
    "ietf-interfaces:interface": {
        "name": NAME,
        "description": "Cree par RESTCONF",
        "type": "iana-if-type:softwareLoopback",
        "enabled": True,
        "ietf-ip:ipv4": {"address": [{"ip": "10.100.100.1", "netmask": "255.255.255.255"}]},
    }
}


def main():
    quiet_tls_warnings()
    action = sys.argv[1] if len(sys.argv) > 1 else "create"
    kw = {"auth": (USER, PASS), "headers": HEADERS, "verify": VERIFY_TLS, "timeout": 15}
    if action == "create":
        r = requests.put(URL, json=BODY, **kw)              # PUT : crée ou remplace l'objet entier
    elif action == "patch":
        r = requests.patch(URL, json={"ietf-interfaces:interface": {"name": NAME, "description": "Modifie par PATCH"}}, **kw)
    elif action == "delete":
        r = requests.delete(URL, **kw)
    else:
        sys.exit(__doc__)
    print(f"{r.request.method} {URL} → HTTP {r.status_code} {r.reason}")
    if r.text:
        print(r.text)


if __name__ == "__main__":
    main()
