# Chapitre 6 — Sorties de référence annotées

État : `lab/solutions/` (OSPF actif, statiques flottantes AD 250, Null0, ECMP, PBR voix, VRF MGMT). Les sorties 1 à 3 correspondent au **niveau 1** (avant OSPF).

---

## 1. `show ip route 203.0.113.42` — R2, Lab 1.1 (plus long préfixe)

```
Routing entry for 203.0.113.0/26                              ► /26 (0-63) gagne sur /24 pour .42 ; .14 tomberait dans le /28 (Null0), .100 dans le /24
  Known via "static", distance 1, metric 0
  Routing Descriptor Blocks:
  * 10.2.3.3                                                  ► le next-hop du /26
      Route metric is 0, traffic share count is 1
```

► La longueur de préfixe est le **premier** critère, avant la distance administrative et la métrique. `show ip route … longer-prefixes` liste les trois entrées ; `show ip cef 203.0.113.14` confirme `Null0` sans passer par la RIB.

## 2. `show ip route static` — R4, Lab 1.2 (statiques récursives)

```
      10.0.0.0/8 is variably subnetted, 11 subnets, 2 masks
S        10.1.0.0/16 [1/0] via 10.2.4.2                      ► [AD/métrique] : statique = 1/0
S        10.2.3.0/24 [1/0] via 10.2.4.2
S        10.255.255.1/32 [1/0] via 10.2.4.2
S        10.255.255.2/32 [1/0] via 10.2.4.2
S        10.255.255.3/32 [1/0] via 10.3.4.3
S     172.16.0.0/16 [1/0] via 10.2.4.2
S*    0.0.0.0/0 [1/0] via 10.4.5.5                           ► S* = candidate default
```

► Une statique récursive n'est installée que si son next-hop est **résolvable par une autre route** (Lab 1.3 : `10.4.5.5` à trois sauts n'apparaît pas tant qu'aucune route ne couvre 10.4.5.0/24, la route par défaut ne comptant pas pour la récursion d'une statique).

## 3. `show ip arp` — R1, Lab 1.4 (statique directement attachée + proxy ARP)

```
Protocol  Address          Age (min)  Hardware Addr   Type   Interface
Internet  10.1.2.1                -   aabb.cc00.1000  ARPA   Ethernet0/0
Internet  10.1.2.2                0   aabb.cc00.2000  ARPA   Ethernet0/0
Internet  198.51.100.1            0   aabb.cc00.2000  ARPA   Ethernet0/0     ► MÊME MAC que R2 : c'est R2 qui a répondu (proxy ARP) pour une adresse à 3 sauts
```

► Sur Ethernet, une statique « vers une interface » oblige le routeur à faire de l'ARP pour **chaque destination** du préfixe : une entrée par hôte distant, et une dépendance au proxy ARP du voisin (`no ip proxy-arp` sur R2 et plus rien ne passe). D'où la recommandation du livre : toujours un next-hop IP sur Ethernet (route « complète » si l'on veut aussi l'interface).

## 4. `show ip route 0.0.0.0` — R1 (statique complète + flottante)

```
Routing entry for 0.0.0.0/0, supernet
  Known via "static", distance 10, metric 0, candidate default path    ► AD 10 : la route principale ; la flottante (AD 210) n'est PAS dans la RIB
  Routing Descriptor Blocks:
  * 10.1.2.2, via Ethernet0/0                                           ► « complète » : next-hop ET interface
      Route metric is 0, traffic share count is 1
```

► Après `shutdown` **des deux côtés** du lien principal, la même commande montre `distance 210` et `10.1.102.2, via Ethernet0/1`. Après `shutdown` d'un **seul** côté (R1), R1 bascule mais R2 continue d'envoyer le retour par e0/0 (toujours up chez lui) : trafic asymétrique puis perdu. Une statique ne voit que **son** interface locale.

## 5. `show ip route 10.255.255.4` — R2 (ECMP statique, Lab 2.1)

```
Routing entry for 10.255.255.4/32
  Known via "static", distance 1, metric 0
  Routing Descriptor Blocks:
  * 10.2.4.4
      Route metric is 0, traffic share count is 1                       ► deux blocs, même part de trafic : ECMP
    10.2.3.3
      Route metric is 0, traffic share count is 1
```

► `show ip cef exact-route 10.2.4.2 10.255.255.4` et `… 10.255.255.2 10.255.255.4` donnent deux interfaces de sortie différentes : CEF répartit **par flux** (hachage source/destination), pas par paquet.

## 6. `show ip route 172.16.10.0` — R2 après OSPF (Lab 2.2, distance administrative)

```
Routing entry for 172.16.10.0/24
  Known via "ospf 1", distance 110, metric 11, type intra area          ► OSPF (110) a remplacé la statique… parce qu'on a relevé celle-ci à 250
  Last update from 10.1.2.1 on Ethernet0/0, 00:04:12 ago
  Routing Descriptor Blocks:
  * 10.1.2.1, from 10.255.255.1, 00:04:12 ago, via Ethernet0/0
      Route metric is 11, traffic share count is 1
```

► Tant que la statique était en AD 10, OSPF (110) restait **hors de la RIB** : il connaissait la route (`show ip ospf database`, `show ip route ospf` ne la montrait pas) mais ne pouvait pas l'installer. La RIB ne garde que la **meilleure AD** pour un préfixe donné. `show ip route 172.16.10.0 255.255.255.0` avec la statique à 250 ne la montre pas non plus : une flottante n'apparaît qu'à la disparition de la route principale.

## 7. `show route-map PBR-VOICE` et `show ip policy` — R2 (Lab 2.3)

```
route-map PBR-VOICE, permit, sequence 10
  Match clauses:
    ip address (access-lists): ACL-VOICE                                ► source 172.16.20.0/24
  Set clauses:
    ip next-hop 10.2.3.3 10.2.4.4                                       ► liste : le 1er next-hop dont l'interface est up est utilisé
  Policy routing matches: 35 packets, 3570 bytes                        ► les compteurs AUGMENTENT : la policy s'applique (ticket T1 : ils augmentent, mais R3 ne répond pas…)
```

```
Interface      Route map
Ethernet0/0    PBR-VOICE                                                ► appliquée en ENTRÉE, sur l'interface par laquelle le trafic ARRIVE (ticket T2)
```

► PBR court-circuite la RIB pour le trafic qui correspond ; le trafic **émis par le routeur lui-même** n'est pas concerné (il faut `ip local policy route-map`, défi D3). Le paquet qui ne correspond à aucune clause `permit` suit la RIB normalement.

## 8. `show vrf` et `show ip route vrf MGMT` — R2 (Lab 2.4)

```
  Name                             Default RD            Protocols   Interfaces
  MGMT                             <not set>             ipv4        Et0/2                 ► VRF-lite : pas de RD nécessaire (pas de MP-BGP)
                                                                     Lo99
```

```
Routing Table: MGMT                                                      ► une table SÉPARÉE
Gateway of last resort is not set

      10.0.0.0/8 is variably subnetted, 4 subnets, 2 masks
C        10.1.2.0/24 is directly connected, Ethernet0/2                  ► le MÊME préfixe que dans la table globale (e0/0), sans conflit
L        10.1.2.2/32 is directly connected, Ethernet0/2
S        10.255.255.1/32 [1/0] via 10.1.2.1                              ► ip route vrf MGMT …
C        10.255.255.2/32 is directly connected, Loopback99
```

► `ping 10.255.255.2` (sans `vrf`) depuis R1 réussit… vers la Lo0 **globale** de R2. `ping vrf MGMT 10.255.255.2 source Loopback99` teste la bonne table. Ticket T3 : `vrf forwarding` tapé **après** `ip address` efface l'adresse (message `% Interface Ethernet0/2 IPv4 disabled and address(es) removed due to enabling VRF MGMT`).

## 9. `traceroute 172.16.99.99 numeric` — R5, Lab 1.6 (avant puis après Null0)

```
  1 10.4.5.4 1 msec 0 msec 0 msec
  2 10.2.4.2 1 msec 0 msec 1 msec
  3 10.2.4.4 1 msec 1 msec 0 msec              ► R2 renvoie à R4 (route par défaut), R4 renvoie à R2 (172.16.0.0/16) : boucle
  4 10.2.4.2 1 msec 0 msec 1 msec
  …  (jusqu'à 30 sauts)
```

Après `ip route 172.16.0.0 255.255.0.0 Null0` sur R2 :

```
  1 10.4.5.4 1 msec 0 msec 0 msec
  2 10.2.4.2 !H  !H  !H                        ► !H = ICMP « host unreachable » : R2 jette le paquet, la boucle est cassée
```

► Les /24 réellement présents (172.16.10.0, 172.16.20.0) restent joignables : plus long préfixe. La route Null0 ne capte que ce qui n'a pas de route plus précise.

## 10. `show ipv6 route static` — R2 (Lab 1.7)

```
S   ::/0 [1/0]
     via 2001:DB8:2:4::4                                                 ► next-hop global : pas d'interface nécessaire
S   2001:DB8:16::/48 [1/0]
     via FE80::1, Ethernet0/0                                            ► next-hop link-local : l'interface est OBLIGATOIRE (une link-local existe sur chaque lien)
S   2001:DB8:FFFF::1/128 [1/0]
     via FE80::1, Ethernet0/0
```

► `ipv6 route ::/0 FE80::2` sans interface est refusé : `% Interface has to be specified for a link-local nexthop`.
