#!/usr/bin/env python3
"""
Chapitre 28 — Les mêmes données en JSON, en XML et en YAML.
    python3 formats.py
"""
import json

import xmltodict
import yaml

DATA = {
    "interface": {
        "name": "Loopback100",
        "description": "Cree par RESTCONF",
        "enabled": True,
        "ipv4": {"address": [{"ip": "10.100.100.1", "netmask": "255.255.255.255"}]},
    }
}

print("== JSON (objets {}, tableaux [], chaînes entre guillemets doubles) ==")
print(json.dumps(DATA, indent=2))
print("\n== XML (balises ouvrantes et fermantes, un seul élément racine) ==")
print(xmltodict.unparse(DATA, pretty=True, full_document=False))
print("\n== YAML (indentation, tirets pour les listes) ==")
print(yaml.safe_dump(DATA, sort_keys=False, allow_unicode=True))
