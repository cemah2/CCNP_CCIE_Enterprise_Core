# Chapitre 9 — Sorties de référence annotées

État : `lab/solutions/` (trois zones, lien R1-R2 en secours coût 100, résumé 172.17.0.0/16 sur R2 et R3, `not-advertise` du LAN de gestion de l'agence 2 et filter-list sur R5). Coûts : Ethernet IOL = 10, loopback = 1.

---

## 1. `show ip ospf | include area|border|Reference` — R2 (ABR)

```
 It is an area border router                                              ► ABR : au moins une interface en zone 0 ET une dans une autre zone
 Reference bandwidth unit is 100 mbps
    Area BACKBONE(0)
        Number of interfaces in this area is 3                            ► Lo0, R2-R3, R2-R4
    Area 1
        Number of interfaces in this area is 1                            ► le lien vers R1
```

► Lab 1.2 : un routeur avec des interfaces en zones 2 et 3 mais **pas** en zone 0 n'affiche pas `area border router` et ne génère aucun LSA de type 3 : les deux zones restent isolées l'une de l'autre.

## 2. `show ip route ospf` — R6 (agence 2, zone 2)

```
      10.0.0.0/8 is variably subnetted, 10 subnets, 2 masks
O IA     10.1.2.0/24 [110/130] via 10.5.6.5, 00:20:01, Ethernet0/0          ► IA = inter-zone (LSA de type 3 régénéré par R5) ; 130 = 10 + 10 + 10 + 100 (lien de secours)
O IA     10.1.3.0/24 [110/40] via 10.5.6.5, 00:20:01, Ethernet0/0
O IA     10.2.3.0/24 [110/30] via 10.5.6.5, 00:20:01, Ethernet0/0
...
O IA     10.255.255.4/32 [110/21] via 10.5.6.5, 00:20:01, Ethernet0/0
O IA     10.255.255.5/32 [110/11] via 10.5.6.5, 00:20:01, Ethernet0/0
      172.16.0.0/24 is subnetted, 1 subnets
O IA     172.16.30.0 [110/31] via 10.5.6.5, 00:20:01, Ethernet0/0           ► datacenter : 10 (R6→R5) + 10 (R5→R4) + 1
```

► **Aucun** 172.17.x : la filter-list de R5 (`area 2 filter-list prefix PL-AREA2-IN in`) bloque les LSA de type 3 vers la zone 2 (Lab 2.6). Avant le filtre, on lisait `O IA 172.17.0.0/16 [110/41]`.

## 3. `show ip ospf database` — R2 (ABR : deux LSDB de zone)

```
            OSPF Router with ID (10.255.255.2) (Process ID 1)

                Router Link States (Area 0)                                ► une section par zone dont R2 est membre
Link ID         ADV Router      Age         Seq#       Checksum Link count
10.255.255.2    10.255.255.2    1201        0x80000012 0x00A4C1 4
10.255.255.3    10.255.255.3    1189        0x80000011 0x00B5D2 4
10.255.255.4    10.255.255.4    1187        0x8000000E 0x00C6E3 4
10.255.255.5    10.255.255.5    1150        0x8000000C 0x00D7F4 3

                Net Link States (Area 0)
Link ID         ADV Router      Age         Seq#       Checksum
10.2.3.3        10.255.255.3    1189        0x80000003 0x00E805         ► type 2 émis par le DR de chaque lien à 2 routeurs (type broadcast, pas de p2p ici)
10.2.4.4        10.255.255.4    1187        0x80000003 0x00F916
10.3.4.4        10.255.255.4    1187        0x80000003 0x000A27
10.4.5.5        10.255.255.5    1150        0x80000002 0x001B38

                Summary Net Link States (Area 0)                           ► type 3 : ce que les ABR injectent DANS la zone 0
Link ID         ADV Router      Age         Seq#       Checksum
10.1.2.0        10.255.255.2    1100        0x80000002 0x002C49         ► R2 annonce les liens de la zone 1…
10.1.2.0        10.255.255.3    1095        0x80000002 0x003D5A         ► … et R3 aussi : un exemplaire par ABR
10.1.3.0        10.255.255.2    1100        0x80000002 0x004E6B
10.1.3.0        10.255.255.3    1095        0x80000002 0x005F7C
10.255.255.1    10.255.255.2    1100        0x80000002 0x00608D
10.255.255.1    10.255.255.3    1095        0x80000002 0x00719E
172.17.0.0      10.255.255.2    300         0x80000001 0x0082AF         ► le RÉSUMÉ (Lab 2.4) a remplacé les quatre /24
172.17.0.0      10.255.255.3    295         0x80000001 0x0093C0
172.18.0.0      10.255.255.5    1150        0x80000003 0x00A4D1         ► … et les LSA de R5 pour la zone 2 (172.18.10.0, 172.18.20.0 ; pas 172.18.99.0 : not-advertise)
172.18.10.0     10.255.255.5    1150        0x80000003 0x00B5E2
172.18.20.0     10.255.255.5    1150        0x80000003 0x00C6F3

                Router Link States (Area 1)
Link ID         ADV Router      Age         Seq#       Checksum Link count
10.255.255.1    10.255.255.1    1203        0x80000010 0x00D704 7       ► 7 liens : 2 transit + Lo0 stub + 4 LAN p2p (chacun = 1 lien p2p… voir sortie 4)
10.255.255.2    10.255.255.2    1201        0x80000009 0x00E815 1
10.255.255.3    10.255.255.3    1189        0x80000009 0x00F926 1

                Summary Net Link States (Area 1)                           ► ce que les ABR injectent DANS la zone 1 : zone 0 + zone 2 résumées
...
```

## 4. `show ip ospf database router 10.255.255.1` — R3 (LSA de type 1 de R1, extrait)

```
  LS age: 412
  Options: (No TOS-capability, DC)
  LS Type: Router Links
  Link State ID: 10.255.255.1                                             ► = RID de l'émetteur pour un type 1
  Advertising Router: 10.255.255.1
  LS Seq Number: 80000010                                                 ► +1 à chaque régénération (Lab 1.4, étape 5) ; l'âge repart à 0
  Checksum: 0xD704
  Length: 108
  Number of Links: 7

    Link connected to: a Transit Network                                  ► lien broadcast avec DR
     (Link ID) Designated Router address: 10.1.3.3                        ► Link ID = adresse du DR
     (Link Data) Router Interface address: 10.1.3.1                       ► Link Data = notre adresse sur ce lien
      Number of MTID metrics: 0
       TOS 0 Metrics: 10

    Link connected to: a Transit Network
     (Link ID) Designated Router address: 10.1.2.2
     (Link Data) Router Interface address: 10.1.2.1
       TOS 0 Metrics: 100                                                 ► le lien de secours (coût 100, Lab 2.1)

    Link connected to: a Stub Network                                     ► Lo0 (type loopback) : stub, /32
     (Link ID) Network/subnet number: 10.255.255.1
     (Link Data) Network Mask: 255.255.255.255
       TOS 0 Metrics: 1

    Link connected to: a Stub Network                                     ► Lo1 en type point-to-point : annoncée comme stub /24 (pas de voisin)
     (Link ID) Network/subnet number: 172.17.10.0
     (Link Data) Network Mask: 255.255.255.0
       TOS 0 Metrics: 1
    ... (Lo2, Lo3, Lo4)
```

► Avec les seuls types 1 et 2 d'une zone, on redessine la zone entière (Lab 1.4, étape 6) : c'est ce que fait SPF.

## 5. `show ip ospf database summary 172.17.0.0` — R5 (deux zones, deux LSA)

```
                Summary Net Link States (Area 0)
  LS age: 310
  LS Type: Summary Links(Network)
  Link State ID: 172.17.0.0 (summary Network Number)
  Advertising Router: 10.255.255.2                                        ► reçu de R2…
  Network Mask: /16
        MTID: 0         Metric: 11                                        ► métrique du résumé = plus petit composant : 10 + 1 (Lab 2.4, étape 3)
  ...
  Advertising Router: 10.255.255.3                                        ► … et de R3
        MTID: 0         Metric: 11

                Summary Net Link States (Area 2)
  Link State ID: 172.17.0.0 (summary Network Number)
  Advertising Router: 10.255.255.5                                        ► RÉGÉNÉRÉ par R5 pour la zone 2 : annonceur = R5
  Network Mask: /16
        MTID: 0         Metric: 31                                        ► 10 (R5→R4) + 10 (R4→R2/R3) + 11 : l'ABR ajoute SON coût vers l'ABR amont
```

► Un LSA de type 3 n'est jamais inondé tel quel d'une zone à l'autre : l'ABR le **recrée** en son nom avec sa propre métrique. Règle de la zone discontiguë (Lab 2.3) : un ABR n'utilise les LSA de type 3 reçus de la zone 0 que s'ils arrivent **par** la zone 0.

## 6. `show ip route 172.17.0.0 255.255.0.0` — R2 (route de rejet du résumé)

```
Routing entry for 172.17.0.0/16
  Known via "ospf 1", distance 110, metric 11, type intra area            ► AD 110 ici (OSPF), contre 5 pour EIGRP
  Routing Descriptor Blocks:
  * directly connected, via Null0                                         ► tout ce qui est dans 172.17.0.0/16 sans route /24 est jeté (anti-boucle)
      Route metric is 11, traffic share count is 1
```

Avec `area 1 range 172.17.0.0 255.255.0.0 cost 45` sur R3 : R4 voit `[110/55]` via R3 contre `[110/21]` via R2 et n'utilise plus que R2. Le `cost` fige la métrique du résumé, qui sinon suit le meilleur composant (défi D4).

## 7. `show ip route 172.17.10.0` — R2 (Lab 2.1, intra-zone avant inter-zone)

```
Routing entry for 172.17.10.0/24
  Known via "ospf 1", distance 110, metric 101, type intra area           ► 100 (lien de secours) + 1 : INTRA-zone, choisie malgré un coût de 21 possible via R3
  Last update from 10.1.2.1 on Ethernet0/0, 00:05:40 ago
  Routing Descriptor Blocks:
  * 10.1.2.1, from 10.255.255.1, 00:05:40 ago, via Ethernet0/0
      Route metric is 101, traffic share count is 1
```

► R2 est **dans** la zone 1 : il connaît 172.17.10.0/24 par un LSA de type 1 (intra) et par le type 3 de R3 (inter, coût 10 + 11 = 21). Règle : intra-zone > inter-zone, **avant** la métrique. R4, qui n'est qu'en zone 0, compare deux routes inter-zones et choisit la moins chère (via R3).

## 8. `show ip route 10.2.3.0` — R4 (ECMP, Lab 2.2)

```
Routing entry for 10.2.3.0/24
  Known via "ospf 1", distance 110, metric 20, type intra area
  Routing Descriptor Blocks:
  * 10.3.4.3, from 10.255.255.3, 00:30:00 ago, via Ethernet0/1
      Route metric is 20, traffic share count is 1
    10.2.4.2, from 10.255.255.2, 00:30:00 ago, via Ethernet0/0           ► deux chemins à 20 : ECMP (maximum-paths 4 par défaut)
      Route metric is 20, traffic share count is 1
```

## 9. `show ip prefix-list` et `show ip ospf | section Area 2` — R5 (Lab 2.6)

```
ip prefix-list PL-AREA2-IN: 2 entries
   seq 5 deny 172.17.0.0/16 le 32                                         ► « le 32 » : le /16 ET tout ce qu'il contient (sinon seul le /16 exact serait filtré)
   seq 10 permit 0.0.0.0/0 le 32                                          ► tout le reste
```

```
    Area 2
        Number of interfaces in this area is 1
        Area has no authentication
        Area ranges are
           172.18.99.0/24 Passive DoNotAdvertise                          ► Lab 2.5 : le LAN de gestion ne sort pas de la zone 2
        Inbound filter prefix list PL-AREA2-IN                            ► Lab 2.6 : les type 3 vers la zone 2 passent par la prefix-list
```

► `area 2 filter-list prefix X in` filtre ce qui **entre** dans la zone 2 (quelle que soit la zone d'origine) ; `area 0 filter-list prefix X out` filtre ce qui **sort** de la zone 0 vers toutes les autres zones de cet ABR. Avec une zone 3 derrière R5, la seconde forme la priverait aussi des réseaux de l'agence 1.
