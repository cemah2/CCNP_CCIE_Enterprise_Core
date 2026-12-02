# Chapitre 7 — Sorties de référence annotées

État : les sorties 1 à 5 sont en **mode classique** (niveau 1, comme le livre) ; 6 à 9 après le passage en **mode nommé** (`lab/solutions/`, wide metrics, variance 2, résumé 172.17.0.0/16).

---

## 1. `show ip eigrp neighbors` — R1

```
EIGRP-IPv4 Neighbors for AS(100)
H   Address                 Interface              Hold Uptime   SRTT   RTO  Q  Seq
                                                   (sec)         (ms)       Cnt Num
2   10.1.4.4                Et0/2                    13 00:12:41    8   100  0  27     ► Hold décompte depuis 15 et se recharge à chaque Hello (5 s)
1   10.1.3.3                Et0/1                    11 00:12:45    6   100  0  31
0   10.1.2.2                Et0/0                    14 00:12:50    9   100  0  40     ► Q Cnt = 0 : rien en attente ; un Q Cnt qui monte = voisin qui n'acquitte plus
```

► H = ordre de découverte. SRTT/RTO servent au transport fiable (RTP). Un voisin qui apparaît et disparaît (`%DUAL-5-NBRCHANGE … holding time expired` ou `retry limit exceeded`) : ticket T5.

## 2. `show ip eigrp topology 172.16.30.0/24` — R1 (classique)

```
EIGRP-IPv4 Topology Entry for AS(100)/ID(10.255.255.1) for 172.16.30.0/24
  State is Passive, Query origin flag is 1, 1 Successor(s), FD is 3328        ► Passive = stable ; FD = meilleure métrique CONNUE (plancher pour la faisabilité)
  Descriptor Blocks:
  10.1.2.2 (Ethernet0/0), from 10.1.2.2, Send flag is 0x0
      Composite metric is (3328/3072), route is Internal                     ► (métrique totale / RD annoncée par R2) : 3072 < 3328 : successeur
      Vector metric:
        Minimum bandwidth is 1000000 Kbit
        Total delay is 30 microseconds                                       ► 3 × 10 µs (R1-R2, R2-R4, Lo1 de R4)
        Reliability is 255/255
        Load is 1/255
        Minimum MTU is 1500
        Hop count is 2
        Originating router is 10.255.255.4
  10.1.4.4 (Ethernet0/2), from 10.1.4.4, Send flag is 0x0
      Composite metric is (3840/2816), route is Internal                     ► RD 2816 < FD 3328 : condition de faisabilité VRAIE → successeur faisable
      Vector metric:
        Minimum bandwidth is 1000000 Kbit
        Total delay is 50 microseconds                                       ► 40 µs (lien direct) + 10 µs
        ...
        Hop count is 1
```

► Le chemin via R3 n'apparaît **pas** ici : `show ip eigrp topology all-links` le montre avec `(5632/5376)` : RD 5376 ≥ FD 3328, non faisable, donc caché de la vue par défaut. Vérification de la formule classique : métrique = 256 × (10⁷ / BP_min_kbit + Σ délai_en_dizaines_de_µs) = 256 × (10 + 3) = 3328.

## 3. `debug eigrp fsm` — R1, Lab 1.4 (perte du successeur, FS disponible)

```
EIGRP-IPv4(100): Find FS for dest 172.16.30.0/24. FD is 3328, RD is 3328 on tid 0
EIGRP-IPv4(100): 10.1.4.4 metric 3840/2816 found Dmin is 3840                    ► un FS existe : pas de requête, pas d'état Active
EIGRP-IPv4(100): Removing dest 172.16.30.0/24, nexthop 10.1.2.2
EIGRP-IPv4(100): RT installed 172.16.30.0/24 via 10.1.4.4                        ► bascule locale, sous la seconde ; nouvelle FD = 3840
```

Lab 1.5 (plus aucun FS) :

```
EIGRP-IPv4(100): Find FS for dest 172.16.30.0/24. FD is 3328, RD is 3328 on tid 0
EIGRP-IPv4(100): 10.1.3.3 metric 5632/5376 not found Dmin is 5632                ► aucun FS : la route passe ACTIVE
EIGRP-IPv4(100): Dest 172.16.30.0/24 entering active state for tid 0.
EIGRP-IPv4(100): Rcv reply for 172.16.30.0/24 from 10.1.3.3                      ► R3 répond avec son chemin
EIGRP-IPv4(100): Dest 172.16.30.0/24 entering passive state for tid 0.
```

► `show ip eigrp traffic` : les compteurs *Queries sent* (R1) et *Replies received* montent. Une route qui reste Active > 90 s = SIA (*stuck in active*).

## 4. `show ip route 172.16.30.0` — R1 avec `variance 2` (Lab 2.1)

```
Routing entry for 172.16.30.0/24
  Known via "eigrp 100", distance 90, metric 3328, type internal
  Redistributing via eigrp 100
  Last update from 10.1.4.4 on Ethernet0/2, 00:00:18 ago
  Routing Descriptor Blocks:
  * 10.1.4.4, from 10.1.4.4, 00:00:18 ago, via Ethernet0/2
      Route metric is 3840, traffic share count is 13                         ► part de trafic ∝ 1/métrique : 3840 → 13, 3328 → 15 (≈ 1 : 1,15)
      Total delay is 50 microseconds, minimum bandwidth is 1000000 Kbit
      ...
    10.1.2.2, from 10.1.2.2, 00:00:18 ago, via Ethernet0/0
      Route metric is 3328, traffic share count is 15
```

► Variance minimale = plafond(3840 / 3328) = **2**. Avec `variance 5`, le chemin via R3 (5632 < 5 × 3328) n'est **toujours pas** installé : la variance ne contourne jamais la condition de faisabilité.

## 5. `show ip protocols` — R1 (extrait, classique)

```
Routing Protocol is "eigrp 100"
  ...
  EIGRP-IPv4 Protocol for AS(100)
    Metric weight K1=1, K2=0, K3=1, K4=0, K5=0                                ► doivent être IDENTIQUES entre voisins (ticket T1 : %DUAL-5-NBRCHANGE … K-value mismatch)
    NSF-aware route hold timer is 240
    Router-ID: 10.255.255.1
    Topology : 0 (base)
      Active Timer: 3 min                                                      ► délai avant SIA
      Distance: internal 90 external 170
      Maximum path: 4
      Maximum hopcount 100
      Maximum metric variance 1
  Automatic Summarization: disabled
  Maximum path: 4
  Routing for Networks:
    10.0.0.0
    172.16.0.0
  Passive Interface(s):
    Loopback0
    Loopback1
```

## 6. `show eigrp protocols` — R1 (mode nommé, Lab 2.3)

```
EIGRP-IPv4 VR(NETCORP) Address-Family Protocol for AS(100)
  Metric weight K1=1, K2=0, K3=1, K4=0, K5=0 K6=0                              ► K6 n'existe qu'en wide metrics
  Metric rib-scale 128                                                         ► la métrique 64 bits est divisée par 128 avant d'entrer dans la RIB (32 bits)
  Metric version 64bit
  Soft SIA disabled
  NSF-aware route hold timer is 240
  Router-ID: 10.255.255.1
  Topology : 0 (base)
    Active Timer: 3 min
    Distance: internal 90 external 170
    Maximum path: 4
    Maximum hopcount 100
    Maximum metric variance 2
```

## 7. `show ip eigrp topology 172.16.30.0/24` — R1 (mode nommé, wide metrics)

```
EIGRP-IPv4 VR(NETCORP) Topology Entry for AS(100)/ID(10.255.255.1) for 172.16.30.0/24
  State is Passive, Query origin flag is 1, 1 Successor(s), FD is 2621440, RIB is 20480     ► FD (64 bits) = 65536 × (10 + 30) ; RIB = FD / 128
  Descriptor Blocks:
  10.1.2.2 (Ethernet0/0), from 10.1.2.2, Send flag is 0x0
      Composite metric is (2621440/1966080), route is Internal                              ► ≠ 3328 × 256 : en wide, le délai compte en µs (30) et non en dizaines de µs (3), avec un facteur 65536
      Vector metric:
        Minimum bandwidth is 1000000 Kbit
        Total delay is 30000000 picoseconds                                                 ► les délais sont maintenant en PICOSECONDES
        Reliability is 255/255
        Load is 1/255
        Minimum MTU is 1500
        Hop count is 2
        Originating router is 10.255.255.4
```

► Entre R4 (nommé) et R5 (classique), l'adjacence tient : R4 convertit les métriques dans ses mises à jour vers un voisin classique (W4). La compatibilité se vérifie avec `show ip eigrp neighbors detail` (ligne *Version*).

## 8. `show ip route eigrp` — R1 après le résumé sur R4 (Lab 2.4)

```
      172.17.0.0/16 [90/1536] via 10.1.2.2, 00:01:02, Ethernet0/0                 ► UN préfixe au lieu de quatre /24 ; métrique = celle du MEILLEUR composant
```

Sur R4 : `show ip route 172.17.0.0 255.255.0.0` →

```
Routing entry for 172.17.0.0/16
  Known via "eigrp 100", distance 5, metric 1280, type internal                   ► AD 5 : la route de rejet (Null0) du résumé, locale à R4
  Routing Descriptor Blocks:
  * directly connected, via Null0
```

► Frontière de requêtes : quand R5 Lo1 tombe, R4 cherche un FS pour 172.17.10.0/24 et interroge ses voisins… mais R1 ne connaît que le /16 : il répond aussitôt « inconnu », la requête s'arrête là (`show ip eigrp traffic` sur R1 : *Queries received* +1, *Replies sent* +1, aucune requête relayée).

## 9. Journal : les causes classiques de perte d'adjacence (Lab 2.5, tickets)

```
%DUAL-5-NBRCHANGE: EIGRP-IPv4 100: Neighbor 10.4.5.5 (Ethernet0/3) is down: K-value mismatch         ► metric weights différents (T1)
%DUAL-5-NBRCHANGE: EIGRP-IPv4 100: Neighbor 10.4.5.5 (Ethernet0/3) is down: holding time expired     ► plus de Hello reçus : hold-time trop court en face, lien unidirectionnel (T5)
%DUAL-5-NBRCHANGE: EIGRP-IPv4 100: Neighbor 10.4.5.5 (Ethernet0/3) is down: retry limit exceeded     ► 16 retransmissions sans ACK : MTU, filtrage unicast
%DUAL-5-NBRCHANGE: EIGRP-IPv4 100: Neighbor 10.4.5.5 (Ethernet0/3) is down: Interface PEER-TERMINATION received   ► le voisin a retiré l'interface (passive, no network, shutdown)
```

Un AS différent (R5 en AS 200) ne produit **aucun** message : les Hello de l'AS 200 sont simplement ignorés ; `show ip eigrp neighbors` est vide, `show ip eigrp interfaces` montre 0 pair. Idem pour une authentification différente (hors programme) : seul `debug eigrp packets hello` révèle le rejet.

## 10. `show ip eigrp interfaces detail Ethernet0/0` — R1 (temporisateurs)

```
EIGRP-IPv4 Interfaces for AS(100)
                              Xmit Queue   PeerQ        Mean   Pacing Time   Multicast    Pending
Interface              Peers  Un/Reliable  Un/Reliable  SRTT   Un/Reliable   Flow Timer   Routes
Et0/0                    1        0/0       0/0           9       0/2           50           0
  Hello-interval is 5, Hold-time is 15                                                       ► annoncés au voisin : c'est le voisin qui applique NOTRE hold-time
  Split-horizon is enabled
  Next-hop-self enabled, next-hop info forwarded, no-next-hop-self: disabled
  ...
```

► Hello différents de part et d'autre : l'adjacence tient (le hold-time est transporté dans le Hello). Hold-time **inférieur** au Hello du voisin : le voisin expire avant le Hello suivant → flapping (T5).
