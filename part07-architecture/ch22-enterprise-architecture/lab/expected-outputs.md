# Chapitre 22 — Sorties de référence annotées

État : `lab/solutions/` (bloc A en accès L2 : STP + HSRP alignés, bloc B en accès routé avec résumé et BFD, NSF helper sur R1).

---

## 1. `show spanning-tree vlan 10` — SW3 (accès L2, bloc A)

```
VLAN0010
  Spanning tree enabled protocol rstp
  Root ID    Priority    24586                                                      ► SW1 racine du VLAN 10 (24576 + 10)
             Address     aabb.cc00.1000
             Cost        2000000
             Port        1 (Ethernet0/0)
  ...
Interface           Role Sts Cost      Prio.Nbr Type
Et0/0               Root FWD 2000000   128.1    P2p                                 ► vers SW1 : racine ET HSRP actif → trafic optimal
Et0/1               Altn BLK 2000000   128.2    P2p                                 ► vers SW2 : BLOQUÉ. Le « prix » de l'accès L2 : un uplink sur deux ne sert à rien
Et1/0               Desg FWD 2000000   128.3    P2p Edge                            ► PC1
```

► Pour le VLAN 20 (racine SW2, HSRP actif SW2), c'est Et0/0 qui est bloqué sur SW3 : le partage de charge se fait **par VLAN**, jamais par flux. Ticket T1/T2 : racine et HSRP actif désalignés → le trafic entre par SW1 (racine) et ressort par SW2 (actif) via le lien inter-distribution : un saut de plus, et un lien de plus à saturer.

## 2. `show standby brief` — SW1 et SW2

```
SW1
Interface   Grp  Pri P State   Active          Standby         Virtual IP
Vl10        10   110 P Active  local           172.16.10.253   172.16.10.254         ► SW1 actif VLAN 10 (= racine STP du VLAN 10)
Vl20        20   100 P Standby 172.16.20.253   local           172.16.20.254
SW2
Vl10        10   100 P Standby 172.16.10.252   local           172.16.10.254
Vl20        20   110 P Active  local           172.16.20.252   172.16.20.254         ► SW2 actif VLAN 20 (= racine STP du VLAN 20)
```

## 3. `show ip route 198.51.100.1` — SW5 (accès routé, bloc B)

```
Routing entry for 198.51.100.0/24
  Known via "ospf 1", distance 110, metric 21, type inter area                      ► O IA : SW5 est en zone 1, le cœur en zone 0
  Last update from 10.3.105.3 on Ethernet0/1, 00:12:40 ago
  Routing Descriptor Blocks:
  * 10.3.105.3, from 10.255.255.3, 00:12:40 ago, via Ethernet0/1
      Route metric is 21, traffic share count is 1                                   ► DEUX chemins actifs (ECMP) : aucun lien bloqué, aucun FHRP
    10.2.105.2, from 10.255.255.2, 00:12:40 ago, via Ethernet0/0
      Route metric is 21, traffic share count is 1
```

► C'est la différence fondamentale : en accès routé, les deux uplinks transportent du trafic, la convergence est celle de l'IGP (+ BFD), et la passerelle est la SVI locale (pas de HSRP). En contrepartie, un VLAN ne peut pas s'étendre entre deux switchs d'accès.

## 4. `show ip route ospf` — R1 (le cœur ne voit que des résumés)

```
      172.16.0.0/16 is variably subnetted, 3 subnets, 2 masks
O        172.16.10.0/24 [110/11] via 10.1.101.101, 00:30:00, Ethernet0/0           ► bloc A : /24 individuels (zone 0, pas de résumé possible sans ABR)
                        [110/11] via 10.1.102.102, 00:30:00, Ethernet0/1
O        172.16.20.0/24 [110/11] via 10.1.101.101, 00:30:00, Ethernet0/0
                        [110/11] via 10.1.102.102, 00:30:00, Ethernet0/1
O IA     172.16.112.0/23 [110/21] via 10.1.3.3, 00:10:00, Ethernet0/3              ► bloc B : UN /23 (area 1 range sur R2 ET R3)
                         [110/21] via 10.1.2.2, 00:10:00, Ethernet0/2
```

► Résumé sur un seul ABR : l'autre continue d'annoncer les /24, plus spécifiques, et attire tout le trafic (Lab 2.2).

## 5. `show bfd neighbors` — R1

```
IPv4 Sessions
NeighAddr                              LD/RD         RH/RS     State     Int
10.1.2.2                                1/1          Up        Up        Et0/2         ► LD/RD : discriminateurs local/distant ; RH/RS = Remote Heard / Remote State
10.1.3.3                                2/2          Up        Up        Et0/3
```

`show bfd neighbors details` : `Session state is UP and using echo function with 100 ms interval`, `Registered protocols: OSPF`. BFD détecte la panne en 3 × 100 ms = **300 ms** et prévient OSPF, au lieu des 40 s du Dead timer (ou 10 s/4 s si l'on avait baissé les Hello).

## 6. Journal d'une bascule (Lab 2.3, `shutdown` de R2 e0/0)

```
R1:
%BFDFSM-6-BFD_SESS_DOWN: BFD-SYSLOG: BFD session ld:1 handle:1,is going Down Reason: ECHO FAILURE   ► BFD d'abord…
%OSPF-5-ADJCHG: Process 1, Nbr 10.255.255.2 on Ethernet0/2 from FULL to DOWN, Neighbor Down: BFD node down   ► … qui fait tomber OSPF immédiatement
SW1 (bloc A, coupure de son uplink) :
%TRACK-6-STATE: 1 interface Et0/0 line-protocol Up -> Down
%HSRP-5-STATECHANGE: Vlan10 Grp 10 state Active -> Speak                           ► priorité 110 − 20 = 90 : SW2 (100, preempt) prend la main
```

► Mesure attendue (Lab 2.3) : bloc A ≈ 1 à 3 pings perdus (HSRP 250/750 ms + ARP gratuit + STP déjà convergé), bloc B < 1 s (BFD 300 ms + SPF). Sans timers courts ni BFD : 10 s (HSRP) et 40 s (OSPF).

## 7. `show ip ospf | include NSF|helper` et `show redundancy` — R1 (Lab 2.4)

```
 IETF NSF helper support enabled                                                    ► R1 AIDE un voisin qui redémarre (il garde ses routes pendant le grace period)
 Cisco NSF helper support enabled
 Non-Stop Forwarding enabled, last NSF restart 00:00:00 ago (took 0 secs)          ► nsf ietf : R1 se déclare capable de redémarrage gracieux
```

```
Redundant System Information :
------------------------------
       Available system uptime = 1 hour, 2 minutes
Switchovers system experienced = 0
              Standby failures = 0
        Last switchover reason = none
                 Hardware Mode = Simplex                                            ► un seul processeur : pas de SSO possible
    Configured Redundancy Mode = Non-redundant
     Operating Redundancy Mode = Non-redundant
              Maintenance Mode = Disabled
                Communications = Down      Reason: Simplex mode
```

► SSO (deux RP, état synchronisé) + NSF (le plan de données continue de commuter pendant le basculement) : le voisin n'y voit rien si tous deux gèrent le GR (graceful restart, signalé) ou le NSR (non-stop routing, interne, sans aide du voisin). Un routeur simplex comme R1 ne peut être que **helper**.

## 8. `show ip ospf interface brief` — SW1 (ABR implicite du bloc A ? non : tout est en zone 0)

```
Interface    PID   Area            IP Address/Mask    Cost  State Nbrs F/C
Vl20         1     0               172.16.20.252/24   1     DR    0/0                 ► SVI passives : annoncées, pas d'adjacence sur le VLAN
Vl10         1     0               172.16.10.252/24   1     DR    0/0
Lo0          1     0               10.255.255.101/32  1     LOOP  0/0
Et0/0        1     0               10.1.101.101/24    10    P2P   1/1                 ► uplink routé, point-to-point
```

► Dans le design L2, les SVI sont annoncées par les deux distributions : R1 voit chaque /24 par deux chemins (sortie 4). Dans le lab chronométré, le bloc A passe en zone 2 pour pouvoir résumer.
