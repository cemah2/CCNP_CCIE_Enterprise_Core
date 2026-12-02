#!/usr/bin/env python3
"""
Chapitre 28 — NETCONF <edit-config> : créer Loopback101 dans le datastore running.
    python3 netconf_edit.py            # crée ou met à jour
    python3 netconf_edit.py delete     # supprime (operation="delete")
"""
import sys

from ncclient import manager

from common import HOST, PASS, USER

CONFIG = """
<config xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
    <interface{op}>
      <name>Loopback101</name>
      <description>Cree par NETCONF</description>
      <type xmlns:ianaift="urn:ietf:params:xml:ns:yang:iana-if-type">ianaift:softwareLoopback</type>
      <enabled>true</enabled>
      <ipv4 xmlns="urn:ietf:params:xml:ns:yang:ietf-ip">
        <address><ip>10.101.101.1</ip><netmask>255.255.255.255</netmask></address>
      </ipv4>
    </interface>
  </interfaces>
</config>"""


def main():
    op = ' xmlns:nc="urn:ietf:params:xml:ns:netconf:base:1.0" nc:operation="delete"' if "delete" in sys.argv else ""
    with manager.connect(host=HOST, port=830, username=USER, password=PASS, hostkey_verify=False,
                         device_params={"name": "iosxe"}, timeout=30) as m:
        reply = m.edit_config(target="running", config=CONFIG.format(op=op))
        print(reply)


if __name__ == "__main__":
    main()
