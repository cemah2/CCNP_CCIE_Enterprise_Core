#!/usr/bin/env python3
"""
Chapitre 28 — NETCONF avec ncclient : capacités, <get-config> filtré, <get> d'état.
    python3 netconf_get.py caps        # modèles YANG annoncés dans le <hello>
    python3 netconf_get.py config      # configuration des interfaces (datastore running)
    python3 netconf_get.py ospf        # état : voisins OSPF (modèle Cisco-IOS-XE-ospf-oper)
"""
import sys

import xmltodict
from ncclient import manager

from common import HOST, PASS, USER

FILTERS = {
    "config": """<filter><interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces"/></filter>""",
    "ospf": """<filter><ospf-oper-data xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-ospf-oper"/></filter>""",
}


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "config"
    with manager.connect(host=HOST, port=830, username=USER, password=PASS, hostkey_verify=False,
                         device_params={"name": "iosxe"}, timeout=30) as m:
        if what == "caps":
            for cap in sorted(c for c in m.server_capabilities if "module=" in c):
                print(cap.split("module=")[1].split("&")[0])
            return
        if what == "config":
            reply = m.get_config(source="running", filter=FILTERS["config"])
        elif what == "ospf":
            reply = m.get(filter=FILTERS["ospf"])
        else:
            sys.exit(__doc__)
        data = xmltodict.parse(reply.xml)
        print(reply.xml if "--xml" in sys.argv else data["rpc-reply"]["data"])


if __name__ == "__main__":
    main()
