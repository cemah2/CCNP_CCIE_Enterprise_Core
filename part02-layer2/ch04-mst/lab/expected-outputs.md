# Chapitre 4 — Sorties de référence annotées

État : `lab/solutions/` (région NETCORP rév. 1, MST1 = 10,30 root SW2, MST2 = 20,40 root SW3, IST root SW1, SW6 hors région en rapid-pvst).

---

## 1. `show spanning-tree mst configuration` — SW2

```
Name      [NETCORP]                                   ► sensible à la casse : « Netcorp » = une autre région
Revision  1     Instances configured 3                ► IST (0) + 2 MSTI
Instance  Vlans mapped
--------  ---------------------------------------------------------------------
0         1-9,11-19,21-29,31-39,41-4094               ► tout ce qui n'est pas mappé ailleurs tombe dans l'IST (dont le 99 !)
1         10,30
2         20,40
-------------------------------------------------------------------------------
```

## 2. `show spanning-tree mst configuration digest` — SW2

```
Name      [NETCORP]
Revision  1     Instances configured 3
Digest          0x3AB68794D602FDF43B21C0B37AC3BBA8       ► calculé sur le MAPPING complet ; identique sur les 5 switchs ou pas de région
Pre-std Digest  0x3A2A3A4E1C2D1F9A8B7C6D5E4F3A2B1C
```

► Trois valeurs à comparer entre switchs : nom, révision, digest. Un seul VLAN ajouté à une instance sur un seul switch (ticket T3) change le digest de ce switch, qui se retrouve **seul dans sa région**. Les voisins voient alors des ports *Boundary* vers lui.

## 3. `show spanning-tree mst 0` — SW1 (root de l'IST / CIST)

```
##### MST0    vlans mapped:   1-9,11-19,21-29,31-39,41-4094
Bridge        address aabb.cc00.1000  priority      0     (0 sysid 0)        ► priorité 0 + instance 0
Root          this switch for the CIST                                        ► root de l'IST ET du CIST (tout le réseau L2, SW6 compris)
Operational   hello time 2 , forward delay 15, max age 20, txholdcount 6
Configured    hello time 2 , forward delay 15, max age 20, max hops    20     ► max hops : le « TTL » des BPDU MST dans la région

Interface        Role Sts Cost      Prio.Nbr Type
---------------- ---- --- --------- -------- --------------------------------
Et0/0            Desg FWD 2000000   128.1    P2p
Et0/1            Desg FWD 2000000   128.2    P2p
```

Sur un switch non-root (SW5) on lirait en plus : `Root address aabb.cc00.1000 priority 0 (0 sysid 0) port Et0/0 path cost 4000000` et `Regional Root address … internal cost 4000000` — le **CIST root** (root global) et le **regional root** (root de l'IST dans la région) sont ici le même switch, SW1.

## 4. `show spanning-tree mst 1` — SW5

```
##### MST1    vlans mapped:   10,30
Bridge        address aabb.cc00.5000  priority      32769 (32768 sysid 1)      ► sysid = n° d'INSTANCE, plus n° de VLAN
Root          address aabb.cc00.2000  priority      1     (0 sysid 1)          ► SW2, priorité 0
              port    Et0/0           cost          4000000   rem hops 18      ► root port vers SW3 ; il reste 18 sauts (20 − 2)

Interface        Role Sts Cost      Prio.Nbr Type
---------------- ---- --- --------- -------- --------------------------------
Et0/0            Root FWD 2000000   128.1    P2p                                ► vers SW3 (4096) plutôt que SW4 (32768) : Bridge ID de l'émetteur
Et0/1            Altn BLK 2000000   128.2    P2p
Et0/2            Altn BLK 2000000   128.3    P2p
Et0/3            Desg FWD 2000000   128.4    P2p Edge                           ► PC2 (VLAN 10 ∈ MST1)
Et1/1            Desg FWD 2000000   128.6    P2p Bound(RSTP)                    ► frontière vers SW6 : hors région, voisin RSTP
```

► Dans `show spanning-tree mst 2` sur le même SW5, Et0/1 et Et0/2 sont **Desg FWD** et c'est SW4 qui bloque : deux instances, deux arbres, un seul jeu de BPDU.

## 5. `show spanning-tree mst interface Ethernet1/1` — SW4 (port de frontière)

```
Ethernet1/1 of MST0 is designated forwarding
Edge port: no             (default)        port guard : none        (default)
Link type: point-to-point (auto)           bpdu filter: disable     (default)
Boundary : boundary       (RSTP)           bpdu guard : disable     (default)     ► BOUNDARY : le voisin n'est pas dans la région
Bpdus sent 2310, received 1152

Instance Role Sts Cost      Prio.Nbr Vlans mapped
-------- ---- --- --------- -------- -------------------------------
0        Desg FWD 2000000   128.6    1-9,11-19,21-29,31-39,41-4094
1        Desg FWD 2000000   128.6    10,30                                     ► sur un port de frontière, les MSTI suivent TOUJOURS le rôle de l'IST
2        Desg FWD 2000000   128.6    20,40
```

Sur un port **interne** (Et0/0), la même commande affiche `Boundary : internal` et des rôles qui peuvent différer d'une instance à l'autre.

## 6. `show spanning-tree vlan 20` — SW6 (hors région, rapid-pvst)

```
VLAN0020
  Spanning tree enabled protocol rstp
  Root ID    Priority    20                              ► SW6 voit le CIST root (SW1, priorité 0) + 20 : la région est UN seul switch pour lui
             Address     aabb.cc00.1000
             Cost        6000000
             Port        1 (Ethernet0/0)                 ► vers SW4 (SW4 et SW5 à coût égal : Bridge ID de l'émetteur, SW4 < SW5)
             Hello Time   2 sec  Max Age 20 sec  Forward Delay 15 sec
```

► Pour **tous** ses VLAN, SW6 voit le même root (SW1) et le même coût : la région ne lui présente que l'IST. Les BPDU PVST+ « simulés » par SW4/SW5 répètent l'information du CIST dans chaque VLAN (W2).

## 7. Journal pendant le Lab 2.4 (cas invalide : SW6 meilleur root pour le VLAN 20 seulement)

```
%SPANTREE-2-PVSTSIM_FAIL: Superior PVST BPDU received on VLAN 20 port Et1/1, claiming root 0:aabb.cc00.6000.
   Invoking root guard to block the port.
```

`show spanning-tree mst 0` sur SW4 : `Et1/1  Desg BKN*2000000  128.6  P2p Bound(PVST) *PVST_Inc`. Règle de la simulation PVST : les BPDU reçus pour les VLAN 2-4094 doivent être **identiques ou meilleurs** (cas où SW6 est root de tout) ou **identiques ou pires** (cas où la région est root) que ceux du VLAN 1. Un mélange = incohérence, port bloqué, `%SPANTREE-2-PVSTSIM_OK` au retour à la normale.

## 8. `show spanning-tree mst 1` — SW4 pendant le Lab 2.5 (SW5 en révision 2)

```
Interface        Role Sts Cost      Prio.Nbr Type
Et0/0            Root FWD 2000000   128.1    P2p
Et0/1            Desg FWD 2000000   128.2    P2p Bound(MSTP)                    ► SW5 est maintenant dans UNE AUTRE région MST
Et0/2            Desg FWD 2000000   128.3    P2p Bound(MSTP)
```

► `Bound(MSTP)` : le voisin parle MST mais avec un autre digest. Les deux régions se voient comme deux « gros switchs » reliés par l'IST ; MST1 et MST2 s'arrêtent à la frontière. Le ticket T1 se lit en une commande : `show spanning-tree mst configuration digest` sur SW5 et sur un voisin.

## 9. `show spanning-tree mst 0` — SW5, Lab 2.2 (piège de l'IST)

```
Interface        Role Sts Cost      Prio.Nbr Type
Et0/1            Root FWD 2000000   128.2    P2p                ► port d'accès VLAN 10, mais l'IST tourne dessus : root port (Port ID 128.2 de SW4 < 128.3)
Et0/2            Altn BLK 2000000   128.3    P2p                ► port d'accès VLAN 99… bloqué dans l'IST : le VLAN 99 (dans l'IST) ne passe plus
```

► Un port d'accès participe à l'IST comme n'importe quel port. Le VLAN de gestion doit vivre dans une instance dont l'arbre suit les liens qui le portent — ou, mieux, tous les liens inter-switchs sont des trunks.
