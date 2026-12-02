# 04 — NetCorp : l'entreprise fil rouge et ses conventions

Tous les labs se déroulent chez **NetCorp**, une entreprise fictive : un siège (HQ), un datacenter, deux agences et deux FAI. Chaque chapitre construit un morceau de son réseau avec des **conventions fixes**. Tu n'as donc jamais à réinventer un plan d'adressage, et tu repères tout de suite une erreur : une adresse « bizarre » est une adresse fausse.

![NetCorp](img/netcorp.svg)

## 1. Identifiants d'équipements

| Type | Nom dans les labs de chapitre | ID numérique |
|---|---|---|
| Routeur | R1, R2 … | n (1-99) |
| Switch | SW1, SW2 … | 100 + n (SW1 = 101) |
| Hôte / PC | PC1, PC2 … | — (adresses .11 à .99) |
| Labs d'intégration | HQ-EDGE1, HQ-CORE1, HQ-ACC1, BR1-RTR… | même logique |

## 2. IPv4

| Usage | Plan | Exemple |
|---|---|---|
| Loopback0 (router-id, gestion) | `10.255.255.<ID>/32` | R2 = 10.255.255.2 · SW1 = 10.255.255.101 |
| Lien point à point entre X et Y (X < Y) | `10.<X>.<Y>.0/24`, X = .X et Y = .Y | R2-SW1 : 10.2.101.0/24 → R2 .2, SW1 .101 |
| VLAN utilisateurs du siège | `172.16.<VLAN>.0/24` | VLAN 10 → 172.16.10.0/24 |
| VLAN utilisateurs de l'agence N | `172.<16+N>.<VLAN>.0/24` | Agence 1, VLAN 10 → 172.17.10.0/24 |
| Passerelle d'un VLAN | `.254`. Avec FHRP (ch. 15) : VIP .254, physiques .252 et .253 | 172.16.10.254 |
| Hôtes | `.11` à `.99` (statiques), DHCP `.100` à `.199` | PC1 = 172.16.10.11 |
| Gestion hors bande (Cloud1) | `192.168.250.<ID>/24`, toolbox = .10 | SW1 = 192.168.250.101 |
| « Internet » simulé | Plages de documentation : `198.51.100.0/24`, `203.0.113.0/24`, `192.0.2.0/24` | Lo de FAI |

> Un /24 sur un lien point à point « gaspille » des adresses, mais il rend chaque sortie `show` lisible d'un coup d'œil. Les /30 et /31 seront pratiqués au chapitre 6.

## 3. IPv6

| Usage | Plan | Exemple |
|---|---|---|
| Loopback0 | `2001:db8:ffff::<ID>/128` | R2 = 2001:db8:ffff::2 |
| Lien X-Y | `2001:db8:<X>:<Y>::/64`, X = ::X et Y = ::Y | R2-SW1 : 2001:db8:2:101::/64 |
| VLAN du siège | `2001:db8:16:<VLAN>::/64` (calqué sur 172.16.<VLAN>) | VLAN 10 → 2001:db8:16:10::/64 |
| VLAN de l'agence N | `2001:db8:<16+N>:<VLAN>::/64` | Agence 1 → 2001:db8:17:10::/64 |
| Passerelle | `::254` | 2001:db8:16:10::254 |

Les chiffres décimaux sont recopiés tels quels dans les hextets : `101` y vaut donc 0x101. C'est voulu, pour la lisibilité.

## 4. VLAN

| ID | Nom | Usage |
|---|---|---|
| 10 | DATA | Postes |
| 20 | VOICE | Téléphonie |
| 30 | SERVERS | Serveurs |
| 40 | GUEST | Invités (filaire et Wi-Fi) |
| 50 | WIFI-CORP | Wi-Fi d'entreprise |
| 99 | MGMT | Gestion en bande des switchs |
| 100-199 | TRANSIT-x | VLAN de transit (à éviter, cf. ch. 1) |
| 666 | PARKING | Ports inutilisés (shutdown) |
| 999 | NATIVE-UNUSED | VLAN natif des trunks, sans aucun hôte |

## 5. Routage, multicast, SD-WAN

| Élément | Valeur |
|---|---|
| AS BGP NetCorp | 65001 (siège), 65002 (agence 1) |
| AS des FAI | 64501 (FAI1), 64502 (FAI2) |
| OSPF | area 0 = siège, area 1 = agence 1 |
| EIGRP | AS / nom `NETCORP` (ch. 7) |
| Groupes multicast | 239.1.1.x (ASM), 232.1.1.x (SSM) |
| SD-WAN | site-id = 100 + n, system-ip = 10.255.0.n, organisation « NetCorp-Lab » |

## 6. Descriptions d'interfaces

Format : `TYPE vers VOISIN interface`, par exemple `TRUNK vers SW2 e0/0` ou `ROUTED vers R2 e0/0`. C'est utile pour le dépannage, et nécessaire pour les scripts d'automatisation des chapitres 28-29.
