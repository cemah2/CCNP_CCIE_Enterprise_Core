# Chapitre 3 — Sorties de référence annotées

État : `lab/solutions/` (SW1 root primary, SW2 secondary, PortFast/BPDU Guard/Loop Guard par défaut sur SW4-SW5, Root Guard sur SW2/SW3 e0/2, récupération err-disable). Les sorties 5 à 8 sont prises **pendant** les expériences des labs 1.5, 2.2 et 2.4.

---

## 1. `show spanning-tree vlan 10` — SW1 après `root primary`

```
VLAN0010
  Spanning tree enabled protocol rstp
  Root ID    Priority    24586                              ► 24576 + 10 : la macro a choisi 24576 (valeur par défaut de « root primary »)
             Address     aabb.cc00.1000
             This bridge is the root
             Hello Time   2 sec  Max Age 20 sec  Forward Delay 15 sec

  Bridge ID  Priority    24586  (priority 24576 sys-id-ext 10)
```

► `show running-config | include spanning-tree vlan` montre `spanning-tree vlan 1,10,20 priority 24576` : la macro n'est **pas** stockée, elle calcule une priorité. Si un autre switch avait déjà une priorité < 24576, la macro aurait pris « 4096 de moins que lui » (Lab 1.1, étape 3). `root secondary` donne toujours 28672, sans calcul.

## 2. `show spanning-tree vlan 10` — SW4, section des interfaces (solution)

```
Interface           Role Sts Cost      Prio.Nbr Type
------------------- ---- --- --------- -------- --------------------------------
Et0/0               Root FWD 2000000   128.1    P2p             ► uplink vers SW2 : jamais Edge
Et0/1               Desg FWD 2000000   128.2    P2p
Et0/2               Desg FWD 2000000   128.3    P2p
Et0/3               Desg FWD 2000000   128.4    P2p Edge        ► PC1 : « Edge » = PortFast actif (passe en FWD sans attendre)
Et1/0               Desg FWD 2000000   128.5    P2p Edge        ► PC3
```

► Avec `spanning-tree portfast default`, seuls les ports **d'accès** deviennent Edge. Si un trunk affichait `Edge`, c'est qu'on a tapé `portfast trunk` dessus (défi D4) : à proscrire sauf cas précis.

## 3. `show spanning-tree summary` — SW4 (solution)

```
Switch is in rapid-pvst mode
Root bridge for: none
Extended system ID           is enabled
Portfast Default             is enabled                        ► Lab 1.4
PortFast BPDU Guard Default  is enabled                        ► Lab 1.5 : BPDU Guard sur tous les ports Edge
Portfast BPDU Filter Default is disabled                       ► laissé désactivé (Lab 2.3 l'a testé puis retiré)
Loopguard Default            is enabled                        ► Lab 2.4
EtherChannel misconfig guard is enabled
UplinkFast                   is disabled
BackboneFast                 is disabled
Pathcost method used         is long
```

## 4. `show spanning-tree interface Ethernet0/2 detail` — SW2 (Root Guard)

```
 Port 3 (Ethernet0/2) of VLAN0010 is designated forwarding
   Port path cost 2000000, Port priority 128, Port Identifier 128.3.
   Designated root has priority 24586, address aabb.cc00.1000
   Designated bridge has priority 28682, address aabb.cc00.2000
   Designated port id is 128.3, designated path cost 2000000
   Timers: message age 0, forward delay 0, hold 0
   Number of transitions to forwarding state: 1
   Link type is point-to-point by default
   Root guard is enabled on the port                              ► la ligne à chercher ; « Loop guard is enabled » pour Loop Guard
   BPDU: sent 1842, received 3                                    ► un designated port ENVOIE ; il n'a reçu que 3 BPDU (au démarrage de SW4)
```

## 5. Journal pendant le Lab 1.5 (BPDU Guard déclenché sur SW4 e0/1)

```
%SPANTREE-2-BLOCK_BPDUGUARD: Received BPDU on port Et0/1 with BPDU Guard enabled. Disabling port.
%PM-4-ERR_DISABLE: bpduguard error detected on Et0/1, putting Et0/1 in err-disable state
%LINEPROTO-5-UPDOWN: Line protocol on Interface Ethernet0/1, changed state to down
%LINK-3-UPDOWN: Interface Ethernet0/1, changed state to down
```

Puis, avec `errdisable recovery cause bpduguard` et un intervalle de 30 s :

```
%PM-4-ERR_RECOVER: Attempting to recover from bpduguard err-disable state on Et0/1
%SPANTREE-2-BLOCK_BPDUGUARD: Received BPDU on port Et0/1 with BPDU Guard enabled. Disabling port.   ► tant que la cause est là, le cycle recommence
```

## 6. `show interfaces status err-disabled` et `show errdisable recovery` — SW4

```
Port      Name               Status       Reason               Err-disabled Vlans
Et0/1     TRUNK vers SW5 e0/ err-disabled bpduguard                          ► la RAISON est affichée : inutile de deviner
```

```
ErrDisable Reason            Timer Status
-----------------            --------------
...
bpduguard                    Enabled                      ► récupération automatique active pour cette cause
...
Timer interval: 30 seconds

Interfaces that will be enabled at the next timeout:

Interface      Errdisable reason      Time left(sec)
---------      -----------------      --------------
Et0/1                bpduguard            17            ► compte à rebours
```

► Sans récupération automatique : `shutdown` / `no shutdown` manuel. Un port err-disabled apparaît `down/down` dans `show ip interface brief`, ce qui le fait confondre avec un câble débranché : toujours passer par `show interfaces status`.

## 7. Journal et `show spanning-tree inconsistentports` pendant le Lab 2.2 (Root Guard)

```
%SPANTREE-2-ROOTGUARD_BLOCK: Root guard blocking port Ethernet0/2 on VLAN0010.     ► sur SW2 ET sur SW3
```

```
Name                 Interface                Inconsistency
-------------------- ------------------------ ------------------
VLAN0010             Ethernet0/2              Root Inconsistent         ► état « ROOT_Inc » dans show spanning-tree vlan 10
Number of inconsistent ports (segments) in the system : 1
```

Dans `show spanning-tree vlan 10` sur SW2 : `Et0/2  Desg BKN*2000000  128.3  P2p *ROOT_Inc`. Le port reste **designated** mais **BKN** (broken) : il ne transmet pas et ne cède pas le rôle. Dès que les BPDU supérieurs cessent (priorité de SW4 retirée), il repasse en FWD seul : `%SPANTREE-2-ROOTGUARD_UNBLOCK`.

► Pourquoi SW3 e0/2 aussi ? SW5 reçoit de SW4 (par les liens parallèles) un BPDU meilleur que celui du vrai root ; il l'adopte et le relaie vers SW3. Root Guard réagit partout où le BPDU supérieur arrive par un port designated.

## 8. Journal pendant le Lab 2.4 (Loop Guard, `shutdown` de SW3 e0/2 seulement)

```
%SPANTREE-2-LOOPGUARD_BLOCK: Loop guard blocking port Ethernet0/0 on VLAN0010.     ► sur SW5 : plus de BPDU sur son root port, lien toujours up
```

`show spanning-tree vlan 10` sur SW5 : `Et0/0  Desg BKN*2000000  128.1  P2p *LOOP_Inc` — sans Loop Guard, e0/0 serait passé **Desg FWD** (SW5 croit le segment vide) et, sur une vraie fibre à un brin cassé, les trames de SW3 auraient continué d'arriver : boucle. Au `no shutdown` : `%SPANTREE-2-LOOPGUARD_UNBLOCK`, récupération automatique.

## 9. `show udld neighbors` — SW2 (Lab 2.5, si l'image accepte UDLD)

```
Port        Device Name     Device ID    Port ID     Neighbor State
----        -----------     ---------    -------     --------------
Et0/2       SW4             1            Et0/0       Bidirectional         ► l'état attendu ; « Unknown » tant que l'écho n'est pas revenu
```

En mode *aggressive*, 8 sondes sans réponse (≈ 8 × 1 s après expiration) placent le port en err-disabled, raison `udld`. Rappel : UDLD agit sur la **couche 2 (liaison)**, Loop Guard sur **STP** ; ils se complètent.

## 10. `show spanning-tree vlan 20` — SW3 (Lab 2.1, partage de charge par VLAN)

```
Interface           Role Sts Cost      Prio.Nbr Type
Et0/0               Root FWD 1000000   128.1    P2p             ► coût abaissé pour le VLAN 20 seulement (spanning-tree vlan 20 cost 1000000)
Et0/1               Desg FWD 2000000   128.2    P2p             ► SW3 est maintenant designated vers SW2 : c'est SW2 e0/1 qui bloque dans ce VLAN
Et0/2               Desg FWD 2000000   128.3    P2p
```

Comparer avec `show spanning-tree vlan 10` sur le même switch : `Et0/1 Altn BLK`. Deux VLAN, deux arbres, un seul réglage.
