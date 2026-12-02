# Chapitre 13 — Sorties de référence annotées

État : `lab/solutions/` (PIM-SM partout, RP = R2 via BSR, R3 DR du LAN, SSM 232/8, IGMPv3 sur le LAN). Les sorties 2 et 3 datent du **niveau 1** en mode dense.

---

## 1. `show ip pim interface` et `show ip igmp interface Ethernet0/2` — R3

```
Address          Interface                Ver/   Nbr    Query  DR     DR
                                          Mode   Count  Intvl  Prior
10.255.255.3     Loopback0                v2/S   0      30     1      10.255.255.3
10.1.3.3         Ethernet0/0              v2/S   1      30     1      10.1.3.3
10.2.3.3         Ethernet0/1              v2/S   1      30     1      10.2.3.3
172.16.10.3      Ethernet0/2              v2/S   1      30     100    172.16.10.3        ► DR PIM du LAN : priorité 100 (sinon : plus HAUTE adresse → R4)
```

```
Ethernet0/2 is up, line protocol is up
  Internet address is 172.16.10.3/24
  IGMP is enabled on interface
  Current IGMP host version is 3                                                     ► ip igmp version 3 (Lab 2.5)
  Current IGMP router version is 3
  IGMP query interval is 60 seconds
  IGMP configured query interval is 60 seconds
  IGMP querier timeout is 120 seconds
  IGMP max query response time is 10 seconds
  Last member query count is 2
  Last member query response interval is 1000 ms
  Inbound IGMP access group is not set
  IGMP activity: 3 joins, 1 leaves
  Multicast routing is enabled on interface
  Multicast TTL threshold is 0
  Multicast designated router (DR) is 172.16.10.3 (this system)                      ► DR PIM = celui qui envoie les Join vers le RP
  IGMP querying router is 172.16.10.3 (this system)                                 ► querier IGMP = plus BASSE adresse : deux élections, deux critères
  Multicast groups joined by this system (number of users):
      224.0.1.40(1)
```

► Sans `dr-priority`, DR = R4 (172.16.10.4, plus haute) et querier = R3 (plus basse) : le Join remonterait par R4 et le flux arriverait par R2-R4 (Lab 2.2).

## 2. `show ip mroute 239.1.1.1` — R4 en **mode dense** (Lab 1.2)

```
(*, 239.1.1.1), 00:02:10/stopped, RP 0.0.0.0, flags: D                               ► D = dense ; RP 0.0.0.0 : pas de RP en dense
  Incoming interface: Null, RPF nbr 0.0.0.0
  Outgoing interface list:
    Ethernet0/1, Forward/Dense, 00:02:10/stopped
    Ethernet0/0, Forward/Dense, 00:02:10/stopped

(172.16.30.50, 239.1.1.1), 00:01:55/00:01:04, flags: PT                              ► P = PRUNED : R4 a perdu l'assert ou n'a aucun récepteur à servir
  Incoming interface: Ethernet0/0, RPF nbr 10.2.4.2                                  ► RPF vers la source : via R2
  Outgoing interface list:
    Ethernet0/1, Prune/Dense, 00:01:55/00:01:04, A                                   ► A = assert winner… pour R3 ; ici l'OIL est en Prune : R4 ne copie pas sur le LAN
```

► En dense, tout le monde reçoit puis élague ; les prunes expirent (≈ 3 min) et l'inondation recommence : « flood and prune ». L'assert sur le LAN se gagne par la **meilleure AD/métrique vers la source**, puis la plus haute adresse ; R3 (lien direct vers R1, coût 10) bat R4 (coût 20).

## 3. `show ip mroute 239.1.1.1` — R3 en **mode sparse**, pendant le flux (Lab 1.4)

```
IP Multicast Routing Table
Flags: D - Dense, S - Sparse, B - Bidir Group, s - SSM Group, C - Connected,
       L - Local, P - Pruned, R - RP-bit set, F - Register flag,
       T - SPT-bit set, J - Join SPT, ...

(*, 239.1.1.1), 00:10:33/stopped, RP 10.255.255.2, flags: SJC                          ► S sparse, J = bascule SPT activée, C = récepteur connecté (IGMP)
  Incoming interface: Ethernet0/1, RPF nbr 10.2.3.2                                  ► arbre partagé : vers le RP (R2) par e0/1
  Outgoing interface list:
    Ethernet0/2, Forward/Sparse, 00:10:33/00:02:27                                   ► le LAN des récepteurs ; le timer est rafraîchi par les rapports IGMP

(172.16.30.50, 239.1.1.1), 00:00:41/00:02:18, flags: JT                              ► T = SPT-bit : le trafic arrive par l'arbre de SOURCE
  Incoming interface: Ethernet0/0, RPF nbr 10.1.3.1                                  ► RPF vers la SOURCE : via R1 directement (plus court que via le RP)
  Outgoing interface list:
    Ethernet0/2, Forward/Sparse, 00:00:41/00:02:27
```

► Séquence du Lab 1.4 : (*,G) Join de R3 vers le RP → Register de R1 vers le RP (tunnel, `show ip pim tunnel`) → le RP joint (S,G) vers R1 → le flux arrive chez R3 par le RP → R3 bascule sur le SPT (Join (S,G) vers R1, Prune (S,G) RP-bit vers R2). Sur R2 après la bascule : (S,G) avec flag **P** ou l'OIL vers R3 en Prune, et `R` (RP-bit).

## 4. `show ip pim rp mapping` — R4, BSR (Lab 2.4)

```
PIM Group-to-RP Mappings

Group(s) 224.0.0.0/4
  RP 10.255.255.2 (?), v2
    Info source: 10.255.255.1 (?), via bootstrap, priority 0, holdtime 150            ► via bootstrap = BSR ; Info source = le BSR (R1), pas le RP
         Uptime: 00:04:12, expires: 00:02:03
```

En Auto-RP (Lab 2.3) : `Info source: 10.255.255.1 (?), elected via Auto-RP` et des entrées pour 224.0.1.39/40 dans `show ip mroute` (flags **DCL** avec `autorp listener` : D pour dense). En statique : `Info source: static`.

## 5. `show ip pim bsr-router` — R4

```
PIMv2 Bootstrap information
  BSR address: 10.255.255.1 (?)
  Uptime:      00:05:02, BSR Priority: 0, Hash mask length: 0
  Expires:     00:01:48
```

► BSR utilise des messages PIM **saut par saut** (224.0.0.13, TTL 1, inondés de voisin en voisin) : aucun groupe multicast à router, donc pas d'astuce `autorp listener`.

## 6. `show ip rpf 172.16.30.50` — R4 (Lab 2.1)

```
RPF information for ? (172.16.30.50)
  RPF interface: Ethernet0/0                                                           ► l'interface par laquelle on ATTEND le flux de cette source
  RPF neighbor: ? (10.2.4.2)
  RPF route/mask: 172.16.30.0/24
  RPF type: unicast (ospf 1)                                                           ► la source de la décision : la table unicast
  Doing distance-preferred lookups across tables
  RPF topology: ipv4 multicast base, originated from ipv4 unicast base
```

► Un paquet multicast reçu sur une autre interface que l'interface RPF est **jeté** (`show ip mroute count` : *RPF failed*). C'est ainsi que PIM évite les boucles, et c'est ce qui change quand on modifie un coût OSPF (Lab 2.1).

## 7. `show ip igmp groups 232.1.1.1 detail` — R3 (SSM, IGMPv3)

```
Flags: L - Local, U - User, SG - Static Group, VG - Virtual Group,
       SS - Static Source, VS - Virtual Source,
       Ac - Group accounted towards access control limit

Interface:      Ethernet0/2
Group:          232.1.1.1
Flags:
Uptime:         00:03:21
Group mode:     INCLUDE                                                                ► IGMPv3 : la liste des SOURCES acceptées
Last reporter:  172.16.10.12                                                           ► PC2
Group source list: (R - Remote, M - SSM Mapping, S - Static,
                    V - Virtual, Ac - Channel accounted towards access control limit,
                    U - URD, PR - Proxy reported)
  Source Address   Uptime    v3 Exp   CSR Exp   Fwd  Flags
  172.16.30.50     00:03:21  00:02:38  stopped   Yes  R                                 ► (S,G) demandé directement : aucun RP nécessaire
```

`show ip mroute 232.1.1.1` sur R3 : **une seule** entrée `(172.16.30.50, 232.1.1.1), flags: sTI` — `s` = groupe SSM, pas de (*,G), pas de Register, pas de bascule : l'arbre de source est construit d'emblée.

## 8. `show ip igmp snooping groups` et `show mac address-table multicast` — SW1

```
Vlan      Group                    Type        Version     Port List
-----------------------------------------------------------------------
10        239.1.1.1                igmp        v2          Et0/0, Et0/1, Et0/2, Et0/3     ► PC1, PC2 + les ports des routeurs (mrouter) ; PAS Et1/0 (PC3)
10        232.1.1.1                igmp        v3          Et0/0, Et0/1, Et0/3
```

```
Vlan    Mac Address       Type        Ports
----    -----------       --------    -----
  10    0100.5e01.0101    IGMP        Et0/0, Et0/1, Et0/2, Et0/3                           ► 239.1.1.1 → 01:00:5e:01:01:01 (23 bits bas copiés)
```

► Calcul : 239.**1.1.1** → bits bas : 1.1.1 = 0x01 0x01 0x01, le bit de poids fort du 2e octet (128) est ignoré ; 01-00-5e + 01-01-01. 32 adresses IP partagent chaque MAC (224.1.1.1, 225.1.1.1… 239.129.1.1). Sans snooping, le flux inonderait tout le VLAN : PC3 le recevrait (sans y répondre).

## 9. `debug ip igmp` — R3, Lab 1.5 (PC1 quitte le groupe)

```
IGMP(0): Received Leave from 172.16.10.11 (Ethernet0/2) for 239.1.1.1
IGMP(0): Received Group record for group 239.1.1.1, mode 3 from 172.16.10.11 for 0 sources   ► (IGMPv3 : TO_IN {} = leave)
IGMP(0): Lower expiration timer to 2000 msec for 239.1.1.1 on Ethernet0/2
IGMP(0): Send v2 Query on Ethernet0/2 for group 239.1.1.1                                   ► requête SPÉCIFIQUE au groupe : « reste-t-il quelqu'un ? »
IGMP(0): Received v2 Report on Ethernet0/2 from 172.16.10.12 for 239.1.1.1                   ► PC2 répond : le groupe reste actif sur le LAN
IGMP(0): Received Group record for group 239.1.1.1, mode 2 from 172.16.10.12 for 0 sources
```

► Si personne ne répond dans *Last member query interval* × *count* (2 × 1 s), l'interface sort de l'OIL et un Prune remonte. IGMPv1 n'avait pas de Leave : départ après expiration seulement.

## 10. `show ip pim tunnel` — R1 (FHR) pendant un flux ASM

```
Tunnel0
  Type       : PIM Encap
  RP         : 10.255.255.2                                                              ► le tunnel d'encapsulation des Register vers le RP
  Source     : 10.255.255.1
  State      : UP
  Last event : Created (00:40:12)
```

Sur R2 (RP) : `Tunnel1 Type : PIM Decap`. Le Register encapsule le **paquet entier** (W3) ; le RP répond Register-Stop dès qu'il reçoit le flux nativement par son (S,G) Join.
