# Chapitre 31 — Sorties de référence annotées

État : `lab/solutions/` (Bidir-PIM au siège, MSDP entre R1 et R3, SSM côté agence).

---

## 1. `show ip pim rp mapping` — R2 (Lab 1.1 / 1.2)

```
PIM Group-to-RP Mappings

Group(s): 239.1.0.0/16, Static
    RP: 10.255.255.1 (?)                                                              ► RP ASM du siège (sparse classique)
Group(s): 239.2.0.0/16, Static, Bidir Mode
    RP: 10.255.1.1 (?)                                                                ► RP bidir : « Bidir Mode » (ip pim rp-address … BIDIR-GROUPS bidir)
```

► Sur R4 (agence), seul `239.1.0.0/16 → 10.255.255.3` apparaît : chaque domaine a son RP, d'où le silence de PC2 au départ.

## 2. `show ip mroute 239.2.2.2` — R2 (Lab 1.2)

```
(*, 239.2.2.2), 00:02:10/00:02:49, RP 10.255.1.1, flags: BC                           ► B = Bidir ; C = récepteur connecté
  Bidir-Upstream: Ethernet0/0, RPF nbr 10.1.2.1                                       ► vers le RP (arbre partagé bidirectionnel)
  Outgoing interface list:
    Ethernet0/1, Forward/Sparse, 00:02:10/00:02:49                                    ► vers PC1
    Ethernet0/0, Bidir-Upstream/Sparse, 00:02:10/stopped                              ► l'amont figure AUSSI en sortie : le trafic monte vers le RP
```

► **Aucune** entrée `(172.16.30.50, 239.2.2.2)` : en bidir il n'y a pas d'état par source, pas de Register, pas de bascule SPT. Les sources envoient simplement vers le RP sur l'arbre partagé ; idéal pour « beaucoup de sources, beaucoup de récepteurs » (visioconférence, trading).

## 3. `show ip pim interface df` — R1 (Lab 1.2)

```
* implies this system is the DF
Interface                RP               DF Winner        Metric     Uptime
Ethernet0/0              10.255.1.1      *10.1.2.1         0          00:03:12         ► R1 est DF sur ce segment (métrique 0 : il PORTE le RP)
Ethernet0/1              10.255.1.1      *10.1.3.1         0          00:03:12
```
```
R2# show ip pim interface df
Interface                RP               DF Winner        Metric     Uptime
Ethernet0/0              10.255.1.1       10.1.2.1         0          00:03:10         ► pas d'astérisque : R1 a gagné (meilleure métrique vers le RP)
Ethernet0/1              10.255.1.1      *10.1.2.2 ... 11          00:03:10         ► R2 est DF vers le LAN de PC1 (seul routeur du segment)
```

► Le **Designated Forwarder** : un seul routeur par segment est autorisé à envoyer le trafic vers le RP (et à le redescendre), élu sur la métrique unicast vers le RP (Offer/Winner/Backoff/Pass). Sans DF, les boucles seraient possibles puisqu'il n'y a pas de contrôle RPF par source.

## 4. `show ip msdp summary` et `show ip msdp peer` — R1 (Lab 2.1)

```
MSDP Peer Status Summary
Peer Address     AS    State    Uptime/  Reset SA    Peer Name
                                Downtime Count Count
10.255.255.3     ?     Up       00:04:31 0     0     ?                                ► TCP 639 établi ; SA Count = SA reçues de ce pair (0 côté R1, c'est lui qui annonce)
```

```
MSDP Peer 10.255.255.3 (?), AS ?
  Connection status:
    State: Up, Resets: 0, Connection source: Loopback0 (10.255.255.1)                 ► connect-source : les deux côtés doivent se correspondre
    Uptime(Downtime): 00:04:31, Messages sent/received: 9/9
    Output messages discarded: 0
    Connection and counters cleared 00:05:02 ago
  SA Filtering:
    Input (S,G) filter: none, route-map: none
    Output (S,G) filter: none, route-map: none                                         ► défi D2 : sa-filter out
  SA-Requests:
    Input filter: none
  Peer ttl threshold: 0
  SAs learned from this peer: 0
  Number of connection transitions to Established state: 1
```

## 5. `show ip msdp sa-cache` — R3 (Lab 2.1)

```
MSDP Source-Active Cache - 1 entries
(172.16.30.50, 239.1.1.1), RP 10.255.255.1, BGP/AS 0, 00:00:12/00:05:48, Peer 10.255.255.3   ► source du siège, annoncée par le RP R1 (originator-id Lo0)
```

► Mécanique : SRC1 envoie → R2 (FHR) **Register** vers R1 → R1, RP, crée (S,G) et génère un **SA** vers ses pairs MSDP → R3 apprend la source ; comme il a un (*,G) pour 239.1.1.1 (PC2), il envoie un **Join (S,G)** vers 172.16.30.50 (RPF via OSPF) → l'arbre source traverse les deux domaines.

```
R3# show ip mroute 239.1.1.1
(*, 239.1.1.1), 00:09:40/stopped, RP 10.255.255.3, flags: S
  Outgoing interface list: Ethernet0/1, Forward/Sparse
(172.16.30.50, 239.1.1.1), 00:00:14/00:02:45, flags: MT                               ► M = appris par MSDP ; T = SPT
  Incoming interface: Ethernet0/0, RPF nbr 10.1.3.1                                   ► vers le siège, interface RPF unicast
  Outgoing interface list: Ethernet0/1, Forward/Sparse
```

## 6. SSM — R4 (Lab 2.2)

```
R4# show ip igmp groups 232.1.1.1 detail
Group:            232.1.1.1
Interface:        Ethernet0/1
Group mode:       INCLUDE                                                              ► IGMPv3 : « je veux CETTE source »
  Source Address   Uptime    v3 Exp   CSR Exp   Fwd  Flags
  172.16.30.50     00:00:08  00:02:52  stopped   Yes  R
R4# show ip mroute 232.1.1.1
(172.16.30.50, 232.1.1.1), 00:00:08/00:02:51, flags: sTI                               ► s = SSM ; aucune entrée (*,G), aucun RP
  Incoming interface: Ethernet0/0, RPF nbr 10.3.4.3
```

► SSM (232/8) : le récepteur connaît la source → Join (S,G) direct, pas de RP, pas de Register, pas de MSDP. C'est pourquoi la coupure de MSDP n'y change rien, et pourquoi SSM est la réponse « inter-domaines simple » quand les applications savent indiquer la source.

## 7. Tableau de choix (livre v1.2, 3.3.d)

| Modèle | Groupes | RP | État | Inter-domaines | Pour |
|---|---|---|---|---|---|
| ASM (PIM-SM) | 224/4 hors 232/8 | oui (statique, Auto-RP, BSR, Anycast) | (*,G) + (S,G) | **MSDP** entre RP | cas général, sources inconnues |
| SSM | 232/8 | non | (S,G) seulement | natif (routage unicast) | IPTV, applications qui connaissent la source |
| Bidir-PIM | au choix (ACL) | oui, bidir, DF par segment | (*,G) seulement | — | nombreuses sources ET récepteurs |

## 8. `debug ip msdp detail` — R1 (extrait, premier paquet de SRC1)

```
MSDP(0): Received 1-byte TCP keepalive from 10.255.255.3
MSDP(0): start_index = 0, mroute_cache_index = 0, Qlen = 0
MSDP(0): Sent entire mroute table, mroute_cache_index = 0, Qlen = 0
MSDP(0): Building SA message from SA cache
MSDP(0): (172.16.30.50/32, 239.1.1.1), RP 10.255.255.1 : added to SA message             ► SA générée à la réception du Register
MSDP(0): 10.255.255.3: Sending SA message, 1 entries, 20 bytes
```
