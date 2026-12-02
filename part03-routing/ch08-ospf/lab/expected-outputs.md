# Chapitre 8 — Sorties de référence annotées

État : `lab/solutions/` + `clear ip ospf process` (R1 DR du segment, R2 BDR, R3/R4 priorité 0, lien R1-R2 point-to-point Hello 2/Dead 8 et coût 5000, référence 100 Gb/s, route par défaut injectée par R4).

---

## 1. `show ip ospf neighbor` — R3 (DROTHER sur le segment)

```
Neighbor ID     Pri   State           Dead Time   Address         Interface
10.255.255.1    100   FULL/DR         00:00:33    10.100.0.1      Ethernet0/0     ► FULL avec le DR
10.255.255.2     50   FULL/BDR        00:00:35    10.100.0.2      Ethernet0/0     ► FULL avec le BDR
10.255.255.4      0   2WAY/DROTHER    00:00:38    10.100.0.4      Ethernet0/0     ► 2WAY entre deux DROTHER : NORMAL, pas une panne
```

► Colonnes : RID du voisin (pas son adresse), priorité, état **/ rôle du voisin** sur ce segment, Dead Time qui se recharge à chaque Hello, adresse IP d'interface du voisin, notre interface. Sur R1 (DR) on lit `FULL/BDR` pour R2 et `FULL/DROTHER` pour R3 et R4, plus `FULL/  -` pour R2 par le lien point-to-point (pas de DR : tiret).

## 2. `show ip ospf interface Ethernet0/0` — R1 (DR)

```
Ethernet0/0 is up, line protocol is up
  Internet Address 10.100.0.1/24, Area 0, Attached via Network Statement           ► méthode d'activation : « Interface Enable » si ip ospf 1 area 0
  Process ID 1, Router ID 10.255.255.1, Network Type BROADCAST, Cost: 10000        ► coût = 100 000 Mb/s (référence) / 10 Mb/s (bande passante d'un Ethernet IOL) → 10000
  Topology-MTID    Cost    Disabled    Shutdown      Topology Name
        0           10000     no          no            Base
  Transmit Delay is 1 sec, State DR, Priority 100                                  ► DR, priorité 100
  Designated Router (ID) 10.255.255.1, Interface address 10.100.0.1
  Backup Designated router (ID) 10.255.255.2, Interface address 10.100.0.2
  Timer intervals configured, Hello 10, Dead 40, Wait 40, Retransmit 5            ► Wait = Dead : délai avant élection si aucun DR n'est annoncé
    oob-resync timeout 40
    Hello due in 00:00:04
  Supports Link-local Signaling (LLS)
  Cisco NSF helper support enabled
  IETF NSF helper support enabled
  Index 1/2/2, flood queue length 0
  Next 0x0(0)/0x0(0)/0x0(0)
  Last flood scan length is 1, maximum is 3
  Last flood scan time is 0 msec, maximum is 1 msec
  Neighbor Count is 3, Adjacent neighbor count is 3                                ► sur un DR, tous les voisins sont adjacents
    Adjacent with neighbor 10.255.255.2  (Backup Designated Router)
    Adjacent with neighbor 10.255.255.3
    Adjacent with neighbor 10.255.255.4
  Suppress hello for 0 neighbor(s)
```

► Sur R3 (DROTHER) la dernière partie donne `Neighbor Count is 3, Adjacent neighbor count is 2` : adjacent seulement avec DR et BDR. Le champ **MTU** n'est pas ici : `show ip ospf interface` ne l'affiche pas ; pour le ticket T2, `show interfaces e0/1 | include MTU` ou `show ip interface e0/1 | include MTU`.

## 3. `show ip ospf interface brief` — R1

```
Interface    PID   Area            IP Address/Mask    Cost  State Nbrs F/C
Lo1          1     0               172.16.10.1/24     1     P2P   0/0          ► loopback en type point-to-point : annoncée en /24
Lo0          1     0               10.255.255.1/32    1     LOOP  0/0          ► type LOOP : toujours /32
Et0/1        1     0               10.1.2.1/24        5000  P2P   1/1          ► coût forcé 5000 : le lien direct devient moins cher que le segment (10000)
Et0/0        1     0               10.100.0.1/24      10000 DR    3/3          ► 3 voisins FULL / 3 voisins
```

► F/C = Full / Count. Sur R3 : `Et0/0 … DROTH 2/3`. Une interface passive apparaît avec `0/0` mais reste **annoncée**.

## 4. `show ip ospf | include ID|Reference|area` — R2

```
 Routing Process "ospf 1" with ID 10.255.255.2                                     ► le router-id (change seulement après clear ip ospf process)
 Reference bandwidth unit is 100000 mbps                                           ► auto-cost reference-bandwidth 100000 : IDENTIQUE partout
    Area BACKBONE(0)
        Number of interfaces in this area is 4
```

Le message IOS au changement de référence : `% OSPF: Reference bandwidth is changed. Please ensure reference bandwidth is consistent across all routers.`

## 5. `show ip route ospf` — R3

```
      10.0.0.0/8 is variably subnetted, 9 subnets, 2 masks
O        10.1.2.0/24 [110/15000] via 10.100.0.2, 00:10:11, Ethernet0/0       ► segment (10000) + interface e0/1 de R2 (5000)
                     [110/15000] via 10.100.0.1, 00:10:11, Ethernet0/0       ► ECMP : deux entrées
O        10.255.255.1/32 [110/10001] via 10.100.0.1, 00:10:11, Ethernet0/0  ► /32 : type loopback ; 10000 + 1
O        10.255.255.2/32 [110/10001] via 10.100.0.2, 00:10:11, Ethernet0/0
O        10.255.255.4/32 [110/10001] via 10.100.0.4, 00:10:11, Ethernet0/0
      172.16.0.0/16 is variably subnetted, 4 subnets, 2 masks
O        172.16.10.0/24 [110/10001] via 10.100.0.1, 00:10:11, Ethernet0/0    ► /24 : la Lo1 de R1 est en type point-to-point
O        172.16.20.0/24 [110/10001] via 10.100.0.2, 00:10:11, Ethernet0/0
O*E2  0.0.0.0/0 [110/1] via 10.100.0.4, 00:08:02, Ethernet0/0               ► E2 : métrique 1 fixe, ne cumule pas le coût interne ; annoncée par R4
```

► Le coût OSPF d'une route = somme des coûts des interfaces de **sortie** traversées depuis ce routeur jusqu'à la destination (la loopback compte 1). Avant `auto-cost`, tout était à 1 et R1 ne pouvait distinguer le lien direct du segment.

## 6. `debug ip ospf adj` — R3, Lab 1.2 (adjacence avec le DR)

```
OSPF-1 ADJ   Et0/0: 2 Way Communication to 10.255.255.1, state 2WAY            ► notre RID est apparu dans son Hello
OSPF-1 ADJ   Et0/0: Nbr 10.255.255.1: Prepare dbase exchange
OSPF-1 ADJ   Et0/0: Send DBD to 10.255.255.1 seq 0x1A2B opt 0x52 flag 0x7 len 32   ► flag 0x7 = I|M|MS : « je propose d'être maître »
OSPF-1 ADJ   Et0/0: Rcv DBD from 10.255.255.1 seq 0x1A2B opt 0x52 flag 0x2 len 72 mtu 1500 state EXSTART   ► le DR (RID plus élevé) est maître ; MTU vérifiée ici
OSPF-1 ADJ   Et0/0: NBR Negotiation Done. We are the SLAVE
OSPF-1 ADJ   Et0/0: Nbr 10.255.255.1: Summary List done. State EXCHANGE
OSPF-1 ADJ   Et0/0: Nbr 10.255.255.1: Exchange Done
OSPF-1 ADJ   Et0/0: Nbr 10.255.255.1: Loading Done. State FULL                    ► LSR/LSU terminés
OSPF-1 ADJ   Et0/0: Synchronized with 10.255.255.1, state FULL
```

Ticket T2 (MTU 1400 d'un côté) : la ligne `Rcv DBD … mtu 1500 state EXSTART` est suivie de `Nbr 10.255.255.x has larger interface MTU` et l'état reste **EXSTART/EXCHANGE**. Remède : aligner les MTU (ou `ip ospf mtu-ignore`, en dernier recours).

## 7. Journal : les erreurs d'adjacence (Lab 2.3, tickets)

```
%OSPF-4-ERRRCV: Received invalid packet: mismatched area ID from backbone area from 10.1.2.2, Ethernet0/1        ► zone différente (T3)
%OSPF-4-ERRRCV: Received invalid packet: mismatched hello parameters from 10.100.0.2, Ethernet0/0                  ► Hello/Dead ou masque différents (T1)
%OSPF-4-DUP_RTRID_NBR: OSPF detected duplicate router-id 10.255.255.1 from 10.1.2.2 on interface Ethernet0/1      ► RID en double
%OSPF-5-ADJCHG: Process 1, Nbr 10.255.255.2 on Ethernet0/1 from FULL to DOWN, Neighbor Down: Dead timer expired   ► plus de Hello pendant Dead
%OSPF-5-ADJCHG: Process 1, Nbr 10.255.255.2 on Ethernet0/1 from LOADING to FULL, Loading Done                     ► la bonne nouvelle
```

► Une interface **passive** (T5) ne produit aucun message : le voisin passe simplement en DOWN à l'expiration du Dead (40 s), et `show ip ospf interface e0/0` montre `No Hellos (Passive interface)`.

## 8. `show ip route 172.16.20.0` — R1 (Lab 2.1, objectif B)

```
Routing entry for 172.16.20.0/24
  Known via "ospf 1", distance 110, metric 5001, type intra area                  ► via le lien direct : 5000 + 1 (contre 10001 par le segment)
  Last update from 10.1.2.2 on Ethernet0/1, 00:02:10 ago
  Routing Descriptor Blocks:
  * 10.1.2.2, from 10.255.255.2, 00:02:10 ago, via Ethernet0/1
      Route metric is 5001, traffic share count is 1
```

► Sans `ip ospf cost 5000`, les deux chemins coûteraient 10001 (ECMP). Le coût s'applique sur l'interface de **sortie** du routeur qui calcule ; il n'est pas négocié avec le voisin (R2 peut avoir un coût différent dans l'autre sens). Avec la référence par défaut (100 Mb/s), tout lien IOL coûtait 10 et une loopback 1 : impossible de départager finement, d'où `auto-cost`.

## 9. `show ip ospf database` — R3 (Lab 2.4, zone unique)

```
            OSPF Router with ID (10.255.255.3) (Process ID 1)

                Router Link States (Area 0)                                        ► un LSA de type 1 par routeur de la zone : 4

Link ID         ADV Router      Age         Seq#       Checksum Link count
10.255.255.1    10.255.255.1    412         0x80000008 0x00A1B2 4                  ► Link count = nombre de liens décrits (interfaces + stub)
10.255.255.2    10.255.255.2    398         0x80000007 0x00C3D4 4
10.255.255.3    10.255.255.3    401         0x80000005 0x00E5F6 3
10.255.255.4    10.255.255.4    390         0x80000006 0x001718 3

                Net Link States (Area 0)                                           ► un LSA de type 2 par segment multi-accès avec DR : 1 (le lien p2p n'en a pas)

Link ID         ADV Router      Age         Seq#       Checksum
10.100.0.1      10.255.255.1    412         0x80000003 0x002A3B                    ► Link ID = adresse du DR ; émis PAR le DR

                Type-5 AS External Link States                                     ► la route par défaut de R4

Link ID         ADV Router      Age         Seq#       Checksum Tag
0.0.0.0         10.255.255.4    380         0x80000001 0x004C5D 1
```

► Transition vers le chapitre 9 : les LSA de type 3 (Summary) apparaîtront dès qu'il y aura plusieurs zones.
