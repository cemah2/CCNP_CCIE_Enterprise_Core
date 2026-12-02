# Chapitre 10 — Sorties de référence annotées

État : `lab/solutions/` (OSPFv3 avec les deux familles d'adresses, R3 ABR 0/1, lien R2-R3 point-to-point et sans adresse globale, résumés 2001:db8:17::/48 et 172.17.0.0/16 sur R3).

---

## 1. `show ospfv3` — R4 **avant** le router-id (Lab 1.1)

```
 OSPFv3 1 address-family ipv6
 Router ID 0.0.0.0                                                        ► aucune adresse IPv4 : pas de RID automatique
 %OSPFv3-4-NORTRID: Process OSPFv3-1-IPv6 could not pick a router-id, please configure manually
```

► Le RID reste un entier 32 bits au format IPv4, même sur un routeur sans IPv4. Sans RID, le processus ne démarre pas.

## 2. `show ospfv3 ipv6 neighbor` — R3

```
          OSPFv3 1 address-family ipv6 (router-id 10.255.255.3)

Neighbor ID     Pri   State           Dead Time   Interface ID    Interface
10.255.255.2      1   FULL/  -        00:00:36    4               Ethernet0/1      ► p2p : pas de DR ; Interface ID = ifIndex du voisin (pas une adresse !)
10.255.255.4      1   FULL/BDR        00:00:33    3               Ethernet0/0
```

► Différence majeure avec OSPFv2 : plus de colonne *Address*. Le voisin est identifié par RID + Interface ID, et joint par sa **link-local** (`show ospfv3 neighbor detail` : *Neighbor address fe80::4*). C'est pourquoi le lien R2-R3 fonctionne sans aucune adresse globale (Lab 1.3).

## 3. `show ospfv3 interface Ethernet0/0` — R3 (deux familles, un seul lien)

```
Ethernet0/0 is up, line protocol is up
  Link Local Address FE80::3, Interface ID 3                                ► l'adresse SOURCE de tous les paquets OSPFv3
  Area 1, Process ID 1, Instance ID 0, Router ID 10.255.255.3               ► Instance ID 0 = famille IPv6 (RFC 5838)
  Network Type BROADCAST, Cost: 10
  ...
  Designated Router (ID) 10.255.255.3, local address FE80::3
  Backup Designated router (ID) 10.255.255.4, local address FE80::4         ► DR/BDR désignés par leur link-local
  ...
Ethernet0/0 is up, line protocol is up
  Link Local Address FE80::3, Interface ID 3
  Area 1, Process ID 1, Instance ID 64, Router ID 10.255.255.3              ► Instance ID 64 = famille IPv4 : un second « processus » sur le même lien
  Network Type BROADCAST, Cost: 10
```

► Après le Lab 2.3, `show ospfv3 interface brief` affiche **deux lignes** par interface (AF ipv6, AF ipv4). Les Hello de la famille IPv4 sont eux aussi transportés en IPv6 (W2) : sans IPv6 activé sur l'interface, la famille IPv4 ne fonctionne pas (ticket T4).

## 4. `show ipv6 route ospf` — R1

```
IPv6 Routing Table - default - 11 entries
Codes: ... O - OSPF Intra, OI - OSPF Inter, OE1 - OSPF ext 1, OE2 - OSPF ext 2 ...
O   2001:DB8:3:4::/64 [110/30]
     via FE80::2, Ethernet0/0                                             ► next-hop = LINK-LOCAL du voisin + interface, jamais une adresse globale
OI  2001:DB8:17::/48 [110/31]                                             ► OI = inter-zone ; le résumé de R3 (Lab 2.2)
     via FE80::2, Ethernet0/0
O   2001:DB8:FFFF::2/128 [110/10]
     via FE80::2, Ethernet0/0
O   2001:DB8:FFFF::3/128 [110/20]
     via FE80::2, Ethernet0/0
OI  2001:DB8:FFFF::4/128 [110/31]
     via FE80::2, Ethernet0/0
```

► Avant le résumé, on lisait `OI 2001:DB8:17:10::/64 [110/31]` et `OI 2001:DB8:17:20::/64 [110/31]`. Un `traceroute` IPv6 montre des adresses **globales** dans les réponses (le routeur répond avec l'adresse de l'interface d'entrée si elle en a une, sinon avec une autre adresse globale : défi D1).

## 5. `show ospfv3 database` — R3 (extrait, zone 1)

```
            OSPFv3 1 address-family ipv6 (router-id 10.255.255.3)

                Router Link States (Area 1)
ADV Router       Age         Seq#        Fragment ID  Link count  Bits
 10.255.255.3    412         0x80000006  0            1           B            ► B = ABR ; le Router LSA ne contient plus AUCUN préfixe, que des liens
 10.255.255.4    398         0x80000005  0            1           None

                Net Link States (Area 1)
ADV Router       Age         Seq#        Link ID    Rtr count
 10.255.255.3    412         0x80000002  3          2

                Link (Type-8) Link States (Area 1)                           ► type 8 : un par lien, portée LIEN seulement : link-local et préfixes du lien
ADV Router       Age         Seq#        Link ID    Interface
 10.255.255.3    412         0x80000002  3          Et0/0
 10.255.255.4    398         0x80000002  3          Et0/0

                Intra Area Prefix Link States (Area 1)                      ► type 9 : les PRÉFIXES, séparés de la topologie
ADV Router       Age         Seq#        Link ID    Ref-lstype  Ref-LSID
 10.255.255.3    412         0x80000002  3072       0x2002      3
 10.255.255.4    398         0x80000003  0           0x2001      0

                Inter Area Prefix Link States (Area 1)                       ► type 3 : ce que l'ABR injecte depuis la zone 0
ADV Router       Age         Seq#        Prefix
 10.255.255.3    400         0x80000001  2001:DB8:1:2::/64
 10.255.255.3    400         0x80000001  2001:DB8:16:10::/64
 ...
```

► Lab 1.6 : ajouter une adresse sur R4 Lo2 fait monter la séquence de l'**Intra-Area-Prefix LSA** (0x80000003) et pas celle du Router LSA. Les autres routeurs n'ont donc pas à relancer un SPF complet (SPF partiel : la topologie n'a pas changé).

## 6. `show ospfv3 interface brief` — R3 (après le Lab 2.1 et 2.3)

```
Interface    PID   Area            AF              Cost  State Nbrs F/C
Lo0          1     0               ipv6            1     LOOP  0/0
Et0/1        1     0               ipv6            10    P2P   1/1          ► point-to-point (Lab 2.1) : pas de DR, un seul voisin
Et0/0        1     1               ipv6            10    DR    1/1
Lo0          1     0               ipv4            1     LOOP  0/0          ► la famille IPv4 : mêmes interfaces, mêmes zones
Et0/1        1     0               ipv4            10    P2P   1/1
Et0/0        1     1               ipv4            10    DR    1/1
```

## 7. `show ip route ospfv3` — R1 (famille IPv4 d'OSPFv3)

```
      172.17.0.0/16 is subnetted, 1 subnets
O IA     172.17.0.0 [110/31] via 10.1.2.2, 00:03:12, Ethernet0/0           ► code O IA : identique à OSPFv2 ; next-hop IPv4 résolu via la link-local du voisin
```

► `show ip protocols` affiche `Routing Protocol is "ospfv3 1"`. Les routes IPv4 portées par OSPFv3 ont la même AD (110) et le même code que celles d'OSPFv2.

## 8. `show ipv6 route 2001:DB8:17::/48` — R3 (route de rejet du résumé)

```
Routing entry for 2001:DB8:17::/48
  Known via "ospf 1", distance 110, metric 11, type intra area             ► comme en OSPFv2 : Null0, AD 110, métrique du meilleur composant
  Route count is 1/1, share count 0
  Routing paths:
    directly connected via Null0
```

## 9. Journal : ticket T4 (plus d'IPv6 sur R4 e0/0)

```
%OSPFv3-5-ADJCHG: Process 1, IPv6, Nbr 10.255.255.4 on Ethernet0/0 from FULL to DOWN, Neighbor Down: Interface down or detached
%OSPFv3-5-ADJCHG: Process 1, IPv4, Nbr 10.255.255.4 on Ethernet0/0 from FULL to DOWN, Neighbor Down: Interface down or detached   ► la famille IPv4 tombe AUSSI
```

► `ping 10.3.4.3` depuis R4 répond toujours (IPv4 n'a pas bougé), mais OSPFv3 n'a plus de transport : les deux familles meurent ensemble. Commande décisive : `show ipv6 interface brief` sur R4 (`unassigned` sur e0/0).

## 10. `show ospfv3 ipv6 neighbor detail` — R3, extrait (Lab 1.3)

```
 Neighbor 10.255.255.2
    In the area 0 via interface Ethernet0/1
    Neighbor: interface-id 4, link-local address FE80::2                   ► la preuve : seule la link-local est nécessaire
    Neighbor priority is 1, State is FULL, 6 state changes
    Options is 0x000013 in Hello (V6-Bit, E-Bit, R-Bit)
    Options is 0x000013 in DBD (V6-Bit, E-Bit, R-Bit)
    Dead timer due in 00:00:34
    Neighbor is up for 00:41:02
```

► Bits d'option : **V6** (routage IPv6 actif), **E** (externes acceptés), **R** (routeur actif) ; **AF** apparaît avec la famille IPv4 (Instance ID 64). Deux voisins aux bits AF différents ne s'adjacent pas dans cette famille.
