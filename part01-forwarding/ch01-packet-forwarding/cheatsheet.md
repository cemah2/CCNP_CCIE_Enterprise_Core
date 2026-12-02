# Fiche de commandes — Chapitre 1 : Packet Forwarding

## VLAN et ports

| Tâche | Commande |
|---|---|
| Créer et nommer un VLAN | `vlan 10` → `name DATA` (le VLAN est créé en sortant du sous-mode) |
| Port d'accès | `switchport mode access` · `switchport access vlan {id \| name NOM}` |
| Trunk 802.1Q | `switchport trunk encapsulation dot1q` (si ISL existe) · `switchport mode trunk` |
| VLAN natif | `switchport trunk native vlan 999` — **identique des deux côtés** |
| VLAN autorisés | `switchport trunk allowed vlan {liste \| add \| remove \| except \| all \| none}` |
| MAC statique | `mac address-table static H.H.H vlan 10 {interface e0/1 \| drop}` |
| Vider la table MAC | `clear mac address-table dynamic [address H.H.H \| interface X \| vlan N]` |

## Interfaces L3

| Tâche | Commande |
|---|---|
| Adresse IPv4 (+ secondaire) | `ip address A.B.C.D M.M.M.M [secondary]` |
| Adresse IPv6 (répétable) | `ipv6 address 2001:db8::1/64` |
| Sous-interface | `interface e0/0.30` → `encapsulation dot1Q 30 [native]` → `ip address …` |
| SVI | `interface vlan 10` → `ip address …` → `no shutdown` (+ `ip routing` sur le switch) |
| Port routé | `no switchport` → `ip address …` |
| Hôte simulé (IOL) | `no ip routing` · `ip default-gateway X` · `ipv6 address autoconfig default` |

## Vérification L2

| Commande | Pour voir… |
|---|---|
| `show vlan [brief \| summary \| id N \| name NOM]` | VLAN ↔ ports d'accès |
| `show interfaces trunk` | 1) mode et natif 2) autorisés 3) actifs, *forwarding* et non élagués |
| `show interfaces e0/1 switchport` | mode administratif et opérationnel, VLAN d'accès et natif |
| `show interfaces status` | état (`connected`/`notconnect`/`err-disabled`), VLAN, duplex, vitesse |
| `show mac address-table [dynamic \| address H.H.H \| vlan N \| interface X]` | table CAM |
| `show mac address-table aging-time` | durée de vie des entrées (300 s par défaut) |

## Vérification L3 et CEF

| Commande | Pour voir… |
|---|---|
| `show ip interface brief \| exclude unassigned` | interfaces adressées seulement |
| `show ip interface X` | adresses secondaires, ACL, MTU… |
| `show ipv6 interface brief` | adresses link-local et globales |
| `show ip arp` / `show arp` · `clear ip arp X` / `clear arp-cache` | table ARP |
| `show ipv6 neighbors` | NDP, l'équivalent IPv6 d'ARP |
| `show ip route X` | RIB (next-hop parfois récursif) |
| `show ip cef [X [detail]]` | FIB (récursion résolue) |
| `show ip cef exact-route SRC DST` | chemin exact choisi par CEF (utile avec l'ECMP) |
| `show adjacency [X] detail` | réécriture L2 préparée (MAC dst + src + ethertype) |
| `show interfaces X stats` | compteurs par chemin de commutation (*Processor* / *Route cache*) |
| `show sdm prefer` · `sdm prefer {vlan \| advanced}` + `reload` | template SDM (Catalyst 9k / cat9kv) |

## Pièges classiques

- `switchport trunk allowed vlan 30` **remplace** toute la liste. Il faut utiliser `add`/`remove`.
- Une SVI reste `down` si le VLAN n'existe pas ou si aucun port du VLAN n'est actif.
- Sur une sous-interface, `encapsulation dot1Q` doit venir **avant** `ip address`.
- VLAN natif différent des deux côtés : le trafic non étiqueté atterrit dans un autre VLAN, et CDP le signale.
- `show ip interface brief` n'affiche pas les adresses secondaires.
