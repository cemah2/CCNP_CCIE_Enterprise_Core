# 06 — Blueprint ENCOR 350-401 v1.2 ↔ livre ↔ workbook

Le livre (2e édition) suit l'ancien blueprint v1.1. Depuis le **19 mars 2026**, c'est la **v1.2** qui s'applique :

- le sans-fil est transféré vers la filière CCNP Wireless ;
- le multicast est étendu (SSM, bidir, MSDP) ;
- le domaine 6 devient *Automation and Artificial Intelligence* ;
- DNA Center est renommé **Catalyst Center**, avec des workflows « AI-powered ».

Ce tableau indique où chaque item est traité. Source : [Cisco — 350-401 ENCOR v1.2 Exam Topics](https://learningcontent.cisco.com/documents/marketing/exam-topics/350-401-ENCORE-v1.2.pdf).

| Domaine (poids) | Item v1.2 | Chapitres du livre | Dans le workbook |
|---|---|---|---|
| **1.0 Architecture (15 %)** | 1.1.a Designs 2-tier, 3-tier, fabric, cloud | 22 | ch. 22 (études de cas) |
| | 1.1.b Haute disponibilité : redondance, FHRP, SSO | 15, 22 | ch. 15 (HSRP/VRRP/GLBP), ch. 22 |
| | 1.2 Catalyst SD-WAN : plans de contrôle et de données, avantages et limites | 23 | ch. 23 : **lab SD-WAN 20.9 complet** |
| | 1.3 SD-Access : plans de contrôle et de données, interopérabilité avec le campus traditionnel | 23 | ch. 23 : LISP + VXLAN reconstruits à la main |
| | 1.4 Interpréter des configurations QoS | 14 | ch. 14 (MQC sur IOL et c8000v) |
| **2.0 Virtualisation (10 %)** | 2.1 Hyperviseurs de type 1 et 2, VM, commutation virtuelle | 27 | ch. 27 (ton Proxmox comme terrain d'étude) |
| | 2.2 VRF, tunnels GRE et IPsec | 6, 16 | ch. 6 (VRF-lite), ch. 16 |
| | 2.3 LISP, VXLAN | 16 | ch. 16 (c8000v) |
| **3.0 Infrastructure (30 %)** | 3.1.a Trunks 802.1Q statiques et dynamiques (dépannage) | 1, 5 | ch. 1, ch. 5 + tickets |
| | 3.1.b EtherChannels statiques et dynamiques (dépannage) | 5 | ch. 5 + tickets |
| | 3.1.c RSTP, MST, Root Guard, BPDU Guard | 2, 3, 4 | ch. 2, 3, 4 |
| | 3.2.a Comparer EIGRP et OSPF | 7, 8, 9 | ch. 7-9 |
| | 3.2.b OSPFv2/v3 : multi-area, résumé, filtrage, types de réseau, passive | 8, 9, 10 | ch. 8-10 |
| | 3.2.c eBGP entre voisins directs, sélection du meilleur chemin | 11, 12 | ch. 11-12 |
| | 3.2.d Policy-based routing | 6 | ch. 6 |
| | 3.3.a Interpréter des configurations NTP et PTP | 15 | ch. 15 |
| | 3.3.b NAT/PAT | 15 | ch. 15 |
| | 3.3.c HSRP, VRRP | 15 | ch. 15 |
| | 3.3.d Multicast : RPF, PIM-SM, IGMPv2/v3, **SSM, bidir, MSDP** | 13 (partiel) | ch. 13 + **Δ v1.2** (SSM, bidir, MSDP) |
| **4.0 Assurance (10 %)** | 4.1 debug, debug conditionnel, traceroute, ping, SNMP, syslog | 24 | ch. 24 (toolbox) |
| | 4.2 Flexible NetFlow | 24 | ch. 24 (nfdump) |
| | 4.3 SPAN, RSPAN, ERSPAN | 24 | ch. 24 |
| | 4.4 IP SLA | 24 | ch. 24 |
| | 4.5 **Catalyst Center** : workflows classiques et **AI-powered** | 24 | ch. 24 + DevNet Sandbox + **Δ v1.2** |
| | 4.6 NETCONF et RESTCONF (configure and verify) | 28 | ch. 28 (c8000v) |
| **5.0 Sécurité (20 %)** | 5.1 Lignes, utilisateurs locaux, AAA (authentification, autorisation) | 26 | ch. 26 (ISE TACACS+/RADIUS) |
| | 5.2 ACL, CoPP | 26 | ch. 26 |
| | 5.3 **Sécurité des API REST** | 28 | ch. 28 + **Δ v1.2** |
| | 5.4 Threat defense, sécurité des terminaux, NGFW, **TrustSec, MACsec** | 25 | ch. 25 + **Δ v1.2** |
| **6.0 Automation et IA (15 %)** | 6.1 Interpréter du Python | 28 | ch. 28 (+ les `checks.py` de chaque chapitre) |
| | 6.2 Construire du JSON valide | 28 | ch. 28 |
| | 6.3 YANG | 28 | ch. 28 |
| | 6.4 API Catalyst Center et SD-WAN Manager | 28, 23 | ch. 28 (Sandbox + ton propre SD-WAN Manager) |
| | 6.5 Codes de réponse REST (Catalyst Center, RESTCONF) | 28 | ch. 28 |
| | 6.6 Applets EEM | 29 | ch. 29 |
| | 6.7 Outils avec agent / sans agent | 29 | ch. 29 (Ansible en pratique) |
| **Hors v1.2 (📘)** | Sans-fil (RF, déploiement, roaming, authentification, dépannage) | 17-21 | ch. 17-21, traités en entier |
| | 802.1X / MAB / WebAuth en tant qu'items de configuration | 25 | ch. 25 (gardé : utile en pratique et au CCIE EI) |

## Module « Δ v1.2 » (partie finale)

Ce module couvre ce que la v1.2 ajoute et que le livre traite peu ou pas : PIM SSM, PIM bidir, MSDP, sécurité des API REST, TrustSec et MACsec (description), Catalyst Center et ses workflows d'IA, et le vocabulaire « Catalyst SD-WAN » (Manager, Controller, Validator). → [Chapitre 31 — Module Δ v1.2](../part10-final/ch31-delta-v12/README.md)
