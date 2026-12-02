# Chapitre 2 — Sorties de référence annotées

État : `lab/solutions/` (Rapid PVST+, méthode de coût *long*, temporisateurs par défaut), root = SW1 par la plus petite MAC. Tes MAC diffèrent : si ton root n'est pas SW1, transpose. Les valeurs à retenir (►) sont indépendantes des MAC.

---

## 1. `show spanning-tree vlan 10` — SW1 (root)

```
VLAN0010
  Spanning tree enabled protocol rstp                      ► rstp = rapid-pvst ; « ieee » = pvst (802.1D)
  Root ID    Priority    32778                             ► 32768 + 10 (sys-id-ext = n° de VLAN)
             Address     aabb.cc00.1000
             This bridge is the root                       ► la phrase à chercher en premier
             Hello Time   2 sec  Max Age 20 sec  Forward Delay 15 sec

  Bridge ID  Priority    32778  (priority 32768 sys-id-ext 10)
             Address     aabb.cc00.1000
             Hello Time   2 sec  Max Age 20 sec  Forward Delay 15 sec
             Aging Time  300 sec                            ► durée de vie des MAC (tombe à 15 s = Forward Delay après un TC)

Interface           Role Sts Cost      Prio.Nbr Type
------------------- ---- --- --------- -------- --------------------------------
Et0/0               Desg FWD 2000000   128.1    P2p             ► sur le root, TOUS les ports sont Desg
Et0/1               Desg FWD 2000000   128.2    P2p             ► 2 000 000 = coût long d'un 10 Mb/s ; 100 en short
```

► `Prio.Nbr` = priorité de port (128 par défaut) **.** numéro de port. `P2p` = lien full-duplex (RSTP peut faire le handshake). Un port vers un PC sans PortFast est aussi `P2p` (pas `Edge`).

## 2. `show spanning-tree vlan 10` — SW5 (non-root, deux ports bloqués)

```
VLAN0010
  Spanning tree enabled protocol rstp
  Root ID    Priority    32778
             Address     aabb.cc00.1000                     ► MAC du ROOT (SW1), pas la sienne
             Cost        4000000                            ► coût cumulé vers le root : 2 sauts × 2 000 000
             Port        1 (Ethernet0/0)                    ► le root port, en clair
             Hello Time   2 sec  Max Age 20 sec  Forward Delay 15 sec   ► timers REÇUS du root

  Bridge ID  Priority    32778  (priority 32768 sys-id-ext 10)
             Address     aabb.cc00.5000                     ► sa propre MAC
             Hello Time   2 sec  Max Age 20 sec  Forward Delay 15 sec   ► timers LOCAUX (ignorés tant qu'on n'est pas root)
             Aging Time  300 sec

Interface           Role Sts Cost      Prio.Nbr Type
------------------- ---- --- --------- -------- --------------------------------
Et0/0               Root FWD 2000000   128.1    P2p             ► vers SW3 : coût 2 000 000 (SW3) + 2 000 000 (ce port) = 4 000 000
Et0/1               Altn BLK 2000000   128.2    P2p             ► vers SW4 : même coût via SW4 ; SW4 a le plus petit Bridge ID → SW4 est Desg, SW5 bloque
Et0/2               Altn BLK 2000000   128.3    P2p             ► idem, 2e lien parallèle
Et0/3               Desg FWD 2000000   128.4    P2p             ► PC2 : designated (personne en face n'envoie de BPDU)
Et1/0               Desg FWD 2000000   128.5    P2p             ► PC4 (VLAN 20 : n'apparaît pas ici, ce port est en accès VLAN 20… sauf si tu lis VLAN0020)
```

► `Altn` (RSTP) = `BLK` + un chemin de secours vers le root. En 802.1D on lirait `Altn BLK` aussi sur IOS (le rôle est calculé), mais le mot clé de la différence est la ligne `protocol`.
► Si **SW5 e0/1 et e0/2** étaient `Desg` et que SW4 bloquait, c'est que SW5 aurait un Bridge ID plus petit que SW4 : refais la fiche de prédiction avec **tes** MAC.

## 3. `show spanning-tree summary` — SW3

```
Switch is in rapid-pvst mode                                   ► le mode global
Root bridge for: none                                          ► « VLAN0010, VLAN0020 » sur le root
Extended system ID           is enabled                        ► d'où les priorités 32768 + VLAN
Portfast Default             is disabled                       ► (chapitre 3)
PortFast BPDU Guard Default  is disabled
Portfast BPDU Filter Default is disabled
Loopguard Default            is disabled
EtherChannel misconfig guard is enabled
UplinkFast                   is disabled
BackboneFast                 is disabled
Pathcost method used         is long                           ► DOIT être identique partout (ticket T5)

Name                   Blocking Listening Learning Forwarding STP Active
---------------------- -------- --------- -------- ---------- ----------
VLAN0001                     1         0        0          2          3   ► SW3 bloque e0/1 (segment SW2-SW3) dans chaque VLAN
VLAN0010                     1         0        0          3          4
VLAN0020                     1         0        0          3          4
---------------------- -------- --------- -------- ---------- ----------
3 vlans                      3         0        0          8         11
```

## 4. `show spanning-tree interface Ethernet0/1 detail` — SW3 (le port Alternate)

```
 Port 2 (Ethernet0/1) of VLAN0010 is alternate blocking
   Port path cost 2000000, Port priority 128, Port Identifier 128.2.
   Designated root has priority 32778, address aabb.cc00.1000
   Designated bridge has priority 32778, address aabb.cc00.2000       ► le switch DESIGNATED de ce segment = SW2 (plus petit BID que SW3)
   Designated port id is 128.2, designated path cost 2000000          ► coût annoncé par SW2 dans ses BPDU (SON coût vers le root)
   Timers: message age 1, forward delay 0, hold 0
   Number of transitions to forwarding state: 0                        ► ce port n'a jamais transmis
   Link type is point-to-point by default
   BPDU: sent 1, received 412                                          ► un port bloqué REÇOIT des BPDU, n'en émet (presque) pas (W4)
```

► Lecture décisive au ticket T5 : si `Port path cost` vaut 100 ici alors que les voisins annoncent 2 000 000, la méthode de coût de ce switch diffère.

## 5. `show spanning-tree root` — SW4

```
                                        Root    Hello Max Fwd
Vlan                   Root ID          Cost    Time  Age Dly  Root Port
---------------- -------------------- --------- ----- --- ---  ------------
VLAN0001         32769 aabb.cc00.1000   4000000    2   20  15  Et0/0
VLAN0010         32778 aabb.cc00.1000   4000000    2   20  15  Et0/0        ► une ligne par VLAN : root, coût, timers du root, root port
VLAN0020         32788 aabb.cc00.1000   4000000    2   20  15  Et0/0
```

► Méthode du livre pour trouver le root « de proche en proche » : `show spanning-tree root` donne le root port, `show cdp neighbors` dit qui est au bout, on recommence sur ce voisin jusqu'à lire `This bridge is the root`.

## 6. `show spanning-tree vlan 10 detail | include occurr|from|executing` — SW1 (après un TC)

```
 VLAN0010 is executing the rstp compatible Spanning Tree protocol
  Number of topology changes 7 last change occurred 00:00:41 ago
          from Ethernet0/1                                              ► le TC est arrivé par e0/1 : vers SW3 → on continue l'enquête sur SW3
```

Sur SW3 on lira `from Ethernet0/2` (vers SW5), puis sur SW5 `from Ethernet0/3` : le port de PC2 est l'origine (Lab 2.2). En RSTP, le switch qui détecte le changement inonde lui-même le TC (flag TC dans ses BPDU) au lieu de remonter un TCN vers le root.

## 7. `debug spanning-tree events` — SW4, Lab 1.4 en **pvst** (`no shutdown` sur e0/3)

```
*Mar  1 00:12:03.117: STP: VLAN0010 Et0/3 -> listening                 ► t = 0
*Mar  1 00:12:18.118: STP: VLAN0010 Et0/3 -> learning                  ► +15 s (Forward Delay)
*Mar  1 00:12:33.119: STP: VLAN0010 sent Topology Change Notice on Et0/0   ► un TCN remonte par le root port
*Mar  1 00:12:33.119: STP: VLAN0010 Et0/3 -> forwarding                ► +30 s : le PC a enfin le réseau
```

► 30 secondes de pings perdus pour brancher un PC : la raison d'être de PortFast (chapitre 3). En rapid-pvst sans PortFast, même durée (personne ne répond à la *proposal*).

## 8. `debug spanning-tree events` — SW3, scénario C en **pvst** (lien SW1-SW2 coupé)

```
*Mar  1 00:20:00.010: STP: VLAN0010 heard root 32778-aabb.cc00.2000 on Et0/1      ► SW2 se proclame root : BPDU INFÉRIEUR, ignoré…
*Mar  1 00:20:20.015: STP: VLAN0010 Et0/1 -> listening                           ► … jusqu'à Max Age (20 s) : l'ancienne info expire, e0/1 devient Desg
*Mar  1 00:20:35.016: STP: VLAN0010 Et0/1 -> learning
*Mar  1 00:20:50.017: STP: VLAN0010 Et0/1 -> forwarding                          ► 20 + 15 + 15 = 50 s
```

En rapid-pvst, le même scénario tient en une ligne ou deux (`Et0/1 -> forwarding` moins d'une seconde après) : SW3 accepte aussitôt le BPDU inférieur et répond avec l'information du vrai root.

## 9. BPDU TCN vu dans Wireshark (W3, pvst)

```
Spanning Tree Protocol
    Protocol Identifier: Spanning Tree Protocol (0x0000)
    Protocol Version Identifier: Spanning Tree (0)
    BPDU Type: Topology Change Notification (0x80)          ► aucun autre champ : le TCN ne transporte rien d'autre que son existence
```

Et le Config BPDU qui lui répond, en provenance du root port : `BPDU flags: 0x81, Topology Change Acknowledgment, Topology Change`.
