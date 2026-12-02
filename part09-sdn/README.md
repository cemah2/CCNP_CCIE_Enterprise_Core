# Partie IX — SDN et automatisation

| Chapitre | Thèmes | Pratique | Statut |
|---|---|---|---|
| [27. Virtualization](ch27-virtualization/README.md) | hyperviseurs, VM, conteneurs, commutation virtuelle, NFV, OVS-DPDK, PCI passthrough, SR-IOV, ENFV | ton Proxmox, EVE-NG et la toolbox : [`inventaire.py`](ch27-virtualization/inventaire.py), [`ovs-lab.sh`](ch27-virtualization/ovs-lab.sh) | ✅ |
| [28. Foundational Network Programmability Concepts](ch28-programmability/README.md) | API nord / sud, REST, JSON / XML / YAML, YANG, NETCONF, RESTCONF, API de Catalyst Center et de SD-WAN Manager, Python, sécurité des API | c8000v + toolbox : [`scripts/`](ch28-programmability/scripts/) | ✅ |
| [29. Introduction to Automation Tools](ch29-automation-tools/README.md) | EEM, Tcl, Puppet, Chef, SaltStack, Ansible | 3 IOL + toolbox : [`ansible/`](ch29-automation-tools/ansible/) | ✅ |

**Blueprint v1.2** : 2.1 (virtualisation), 4.6 (NETCONF / RESTCONF), 5.3 (sécurité des API) et tout le domaine 6.0 Automation (15 %).

**Ce que cette partie apporte à NetCorp** : un réseau qui se décrit par des modèles de données, se configure par API et par Ansible, et se répare en partie tout seul avec EEM.

> La toolbox ([00-setup/03](../00-setup/03-toolbox-ubuntu.md)) est indispensable dans cette partie : c'est elle qui exécute Python, ncclient, Postman, Ansible, Docker et Open vSwitch.

**Contenu v2 (chaque chapitre)** : `quiz.yaml` (20 QCM format examen : `python3 scripts/quiz.py --chapitre N`), `lab/expected-outputs.md` (sorties annotées), filtres Wireshark dans la section 8, et un **lab chronométré format examen** en section 14 (`check --level 4` ; `ovs-lab.sh exam` pour le chapitre 27).
