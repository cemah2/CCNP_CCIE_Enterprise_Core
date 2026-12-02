# 07 — Carnet de dépannage et commandes décisives

La méthode des tickets ([05-methode.md](05-methode.md) §3) demande de noter, pour chaque panne, la **commande décisive** : celle dont la sortie a révélé la cause. Ce document est le modèle de ce carnet, et une première liste de commandes « qui tranchent », technologie par technologie. Complète-la au fil des chapitres (copie ce fichier dans ta branche `travail`).

## 1. Fiche de ticket (à recopier)

```
Ticket   : ch08 T2                         Date : ……     Durée : …… min
Symptôme : « Le voisinage R1-R2 reste bloqué ; les deux se pinguent. »
Reproduit par : ping 10.1.2.2 (OK) · show ip ospf neighbor (EXSTART/-)
Délimitation : seul le lien R1-R2 est touché ; le segment est FULL
Hypothèse 1 : temporisateurs ? → show ip ospf interface e0/1 (identiques) ✘
Hypothèse 2 : MTU ? → show ip ospf interface e0/1 | include MTU ✔ (1400 ≠ 1500)
Commande décisive : show ip ospf interface Ethernet0/1   (ligne « MTU »)
Correction : no ip mtu 1400
Validation : show ip ospf neighbor → FULL/- ; lab.py check --level 2
Leçon : EXSTART qui ne progresse pas = MTU (ou unicast bloqué), jamais les timers.
```

Enregistre ensuite : `python3 scripts/lab.py ticket part03-routing/ch08-ospf T2 --resolu --note "show ip ospf interface | i MTU"`.

## 2. Lire un symptôme : quelle couche d'abord ?

| Symptôme | Commence par | Pourquoi |
|---|---|---|
| « même la passerelle ne répond pas » | couche 2 : `show interfaces status`, `show vlan brief`, `show mac address-table` | si l'hôte ne joint pas son /24, le routage n'y est pour rien |
| « ça marche en IPv6 mais pas en IPv4 » (ou l'inverse) | ACL, NAT, PBR : ce qui ne touche qu'une famille | la couche 2 est commune aux deux |
| « une adjacence reste bloquée » | la sortie détaillée de l'interface du protocole | timers, MTU, zone, authentification s'y lisent |
| « le chemin a changé sans intervention » | métriques et préférences : `show ip route x.x.x.x`, `show ip bgp x.x.x.x` | une panne silencieuse ailleurs déplace le trafic |
| « ça coupe toutes les N secondes » | temporisateurs et flapping : `show logging`, `show interfaces counters errors` | périodicité = un timer qui expire |
| « ça marchait avant la maintenance » | `show archive config differences` (si archive), `show running-config | section …` | chercher ce qui a changé, pas ce qui est cassé |

## 3. Commandes décisives par technologie (point de départ)

| Technologie | Commande décisive | Ce que l'on y cherche |
|---|---|---|
| VLAN / accès | `show interfaces switchport` | mode opérationnel, VLAN d'accès, VLAN natif, VLAN autorisés et **actifs** |
| Trunk | `show interfaces trunk` | les 4 blocs : mode, allowed, active, **forwarding (not pruned)** |
| Table MAC | `show mac address-table address H.H.H` | le port appris pour une MAC : qui flappe, qui manque |
| STP | `show spanning-tree vlan N` | rôle/état de chaque port, root ID, **« This bridge is the root »** |
| STP (détail) | `show spanning-tree interface e0/x detail` | BPDU envoyées/reçues, gardes actives, coût, priorité |
| Protections STP | `show spanning-tree inconsistentports` · `show errdisable recovery` | ports ROOT_Inc / LOOP_Inc, cause d'err-disable |
| MST | `show spanning-tree mst configuration digest` | nom, révision, **digest** : trois valeurs identiques ou pas de région |
| EtherChannel | `show etherchannel summary` | flags : `SU` bon, `s` suspendu, `D` down, `I` indépendant |
| LACP | `show lacp neighbor` · `show lacp internal` | système-id du voisin, état des ports (A/P, synchro) |
| VTP | `show vtp status` | mode, domaine, **numéro de révision**, dernière modification |
| Routage | `show ip route x.x.x.x` | l'entrée réellement utilisée (plus long préfixe), AD, métrique, âge |
| CEF | `show ip cef x.x.x.x detail` | next-hop résolu, interface de sortie, adjacence |
| ARP / ND | `show ip arp` · `show ipv6 neighbors` | incomplete = L2 cassé ou mauvais VLAN |
| EIGRP | `show ip eigrp topology x.x.x.x/len` | FD, RD, successeur et **successeurs faisables** |
| EIGRP voisins | `show ip eigrp neighbors` · logs `%DUAL-5-NBRCHANGE` | Q count, SRTT, cause de perte (hold time, K-value, AS) |
| OSPF voisins | `show ip ospf neighbor` + `show ip ospf interface X` | état bloqué (INIT, EXSTART), timers, MTU, zone, type de réseau |
| OSPF LSDB | `show ip ospf database router/summary …` | ce que l'ABR annonce vraiment (type 3), préfixes résumés |
| OSPF chemin | `show ip ospf rib` / `show ip route ospf` | intra vs inter-zone, coût cumulé |
| OSPFv3 | `show ospfv3 neighbor` · `show ospfv3 interface` | identique à v2 mais sur link-local, AF ipv4/ipv6 |
| BGP session | `show bgp ipv4 unicast summary` | état (Idle/Active = pas de TCP ; nombre = Established) |
| BGP préfixe | `show bgp ipv4 unicast x.x.x.x` | chemins, **next-hop accessible ?**, meilleur et pourquoi (`best`, `not synchronized`, `inaccessible`) |
| BGP politique | `show bgp ipv4 unicast neighbors X advertised-routes` / `received-routes` | ce qui part réellement, ce qui est filtré |
| Multicast | `show ip mroute G` | flags (S, P, T, J), **RPF nbr**, OIL vide ou non |
| RPF | `show ip rpf S` | interface RPF attendue vs interface de réception |
| PIM | `show ip pim neighbor` · `show ip pim rp mapping` | voisin manquant, RP connu (static, Auto-RP, BSR) |
| IGMP | `show ip igmp groups` · `show ip igmp snooping groups` | le récepteur est-il enregistré, et sur quel port |
| QoS | `show policy-map interface X` | compteurs par classe : classé ? marqué ? **dropped** ? |
| NTP | `show ntp associations` · `show ntp status` | `*` = synchronisé, strate, dispersion ; `unsynchronized` |
| HSRP/VRRP | `show standby brief` · `show vrrp brief` | actif/standby, priorité, preempt, VIP, **track** |
| NAT | `show ip nat translations` · `show ip nat statistics` | traduction créée ? interface inside/outside ? ACL frappée ? |
| GRE/IPsec | `show interface tunnel0` · `show crypto session` · `show crypto ipsec sa` | tunnel up/down (recursive routing !), SA active, compteurs encaps/decaps |
| ACL | `show ip access-lists` | compteurs de correspondance ligne par ligne |
| AAA | `test aaa group tacacs+ user pass legacy` · `debug aaa authentication` | serveur joignable, méthode utilisée, fallback local |
| CoPP | `show policy-map control-plane` | classe qui droppe (souvent trop stricte) |
| ZBFW | `show policy-map type inspect zone-pair sessions` | session créée ? classe par défaut qui droppe ? |
| SNMP/syslog | `show snmp` · `show logging` | compteurs, destinations, niveau |
| NetFlow | `show flow monitor X cache` · `show flow exporter statistics` | flux vus, export réussi |
| IP SLA | `show ip sla statistics` · `show track` | état de la sonde et de l'objet suivi |
| 802.1X | `show authentication sessions interface X details` | méthode, état, VLAN attribué, résultat RADIUS |
| RESTCONF/NETCONF | `show platform software yang-management process` · `show netconf-yang sessions` | processus actifs, sessions |
| EEM | `show event manager history events` · `debug event manager action cli` | déclenchement, commandes exécutées |

## 4. Les réflexes à chronométrer

Le jour de l'examen, les items de lab sont au début et le temps est compté. Entraîne ces cinq réflexes jusqu'à les faire **sans réfléchir** :

1. `show ip interface brief | exclude unassigned` → l'état de toutes les interfaces en une ligne.
2. `show run | section router ospf|router bgp|router eigrp` → la configuration du protocole, sans le reste.
3. `show ip route | begin Gateway` → la table sans le préambule.
4. `show logging | include OSPF|DUAL|BGP|SPANTREE` → les derniers événements du protocole.
5. `show run interface e0/0` → une interface, et seulement elle.
