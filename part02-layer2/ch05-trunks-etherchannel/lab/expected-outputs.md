# Chapitre 5 — Sorties de référence annotées

État : `lab/solutions/` (VTP v3 domaine NETCORP, Po1 LACP avec options avancées, Po13 PAgP, Po24 LACP, Po10 L3, lien DTP figé en trunk nonegotiate).

---

## 1. `show etherchannel summary` — SW1

```
Flags:  D - down        P - bundled in port-channel
        I - stand-alone s - suspended
        H - Hot-standby (LACP only)
        R - Layer3      S - Layer2
        U - in use      f - failed to allocate aggregator

        M - not in use, minimum links not met
        u - unsuitable for bundling
        w - waiting to be aggregated
        d - default port

        A - formed by Auto LAG

Number of channel-groups in use: 3
Number of aggregators:           3

Group  Port-channel  Protocol    Port
------+-------------+-----------+-----------------------------------------------
1      Po1(SU)         LACP      Et0/0(H)    Et0/1(H)    Et0/2(P)    Et0/3(P)     ► SU = L2 en service ; max-bundle 2 : e0/2-3 actifs (port-priority 1), e0/0-1 en Hot-standby
10     Po10(RU)        LACP      Et1/2(P)    Et1/3(P)                             ► RU = couche 3 (no switchport) en service
13     Po13(SU)        PAgP      Et1/0(P)    Et1/1(P)
```

► Lecture des flags en dépannage : `(s)` = membre suspendu (configuration incompatible avec le bundle ou le voisin, ticket T1), `(I)` = stand-alone (pas de réponse LACP/PAgP en face, le port fonctionne seul), `(D)` = down, `SD` sur le Po = bundle sans membre actif, `SM` = *minimum links not met* (Lab 2.4, objectif 4).

## 2. `show lacp neighbor` — SW1 (Po1)

```
Flags:  S - Device is requesting Slow LACPDUs
        F - Device is requesting Fast LACPDUs
        A - Device is in Active mode       P - Device is in Passive mode

Channel group 1 neighbors

Partner's information:

                  LACP port                        Admin  Oper   Port    Port
Port      Flags   Priority  Dev ID          Age    key    Key    Number  State
Et0/0     FP      32768     aabb.cc00.2000  12s    0x0    0x1    0x1     0x3C      ► F = le voisin demande des LACPDU rapides (lacp rate fast) ; P = il est PASSIF
Et0/1     FP      32768     aabb.cc00.2000  14s    0x0    0x1    0x2     0x3C
Et0/2     FP      32768     aabb.cc00.2000   1s    0x0    0x1    0x3     0x3D
Et0/3     FP      32768     aabb.cc00.2000   0s    0x0    0x1    0x4     0x3D      ► Port State 0x3D = Activity|Timeout|Aggregation|Sync|Collecting|Distributing
```

► `show lacp sys-id` sur SW1 : `1, aabb.cc00.1000` — priorité système 1 : c'est SW1 qui choisit les membres actifs (Lab 2.4, objectif 3). Le voisin montre `32768, aabb.cc00.2000`. La plus petite priorité système gagne ; à égalité, la plus petite MAC.

## 3. `show etherchannel port-channel` — SW1, extrait Po1

```
                Port-channels in the group:
                ---------------------------

Port-channel: Po1    (Primary Aggregator)
------------
Age of the Port-channel   = 0d:01h:12m:03s
Logical slot/port   = 16/0          Number of ports = 2                     ► 2 ports agrégés (max-bundle 2)
HotStandBy port = Et0/0                                                     ► le prochain à entrer si un actif tombe
Port state          = Port-channel Ag-Inuse
Protocol            =   LACP
Port security       = Disabled
Minimum Links       = 2                                                     ► port-channel min-links 2 : sous 2 membres, Po1 tombe (flag M)
```

## 4. `show pagp neighbor` — SW1 (Po13)

```
Flags:  S - Device is sending Slow hello.  C - Device is in Consistent state.
        A - Device is in Auto mode.        P - Device learns on physical port.

Channel group 13 neighbors
          Partner              Partner          Partner         Partner Group
Port      Name                 Device ID        Port       Age  Flags   Cap.
Et1/0     SW3                  aabb.cc00.3000   Et0/0        3s SAC     D0001        ► A = le voisin est en mode AUTO (SW1 est desirable)
Et1/1     SW3                  aabb.cc00.3000   Et0/1        5s SAC     D0001
```

## 5. `show interfaces trunk` — SW2 (les Po sont des trunks, pas les membres)

```
Port        Mode             Encapsulation  Status        Native vlan
Po1         on               802.1q         trunking      1                 ► le TRUNK est porté par Po1 ; Et0/0-3 n'apparaissent pas
Po24        on               802.1q         trunking      1

Port        Vlans allowed on trunk
Po1         1-4094
Po24        1-4094
...
```

► Une liste `allowed vlan` différente sur **un seul membre** suspend ce membre (`s`) : la configuration L2 d'un membre doit être identique à celle du Po (ticket T1, Lab 2.6).

## 6. `show vtp status` — SW1 (VTP v3, serveur primaire)

```
VTP Version capable             : 1 to 3
VTP version running             : 3                                       ► v3 : seul le PRIMAIRE modifie la base
VTP Domain Name                 : NETCORP
VTP Pruning Mode                : Disabled
VTP Traps Generation            : Disabled
Device ID                       : aabb.cc00.1000

Feature VLAN:
--------------
VTP Operating Mode                : Primary Server                        ► obtenu par « vtp primary vlan » (exec, non stocké en config)
Number of existing VLANs          : 8
Number of existing extended VLANs : 1                                     ► le VLAN 2000 du Lab 2.3 : propagé en v3 seulement
Maximum VLANs supported locally   : 4096
Configuration Revision            : 14                                    ► le compteur de la « bombe » (Lab 2.2) ; en v3 un secondaire ne peut rien imposer
Primary ID                        : aabb.cc00.1000
Primary Description               : SW1
MD5 digest                        : 0x4D 0x2A 0x1B 0x9C 0x33 0x7E 0x5F 0x08
                                    0x91 0xA2 0xB3 0xC4 0xD5 0xE6 0xF7 0x19
```

Sur SW3 (transparent) : `VTP Operating Mode : Transparent`, révision **0**, et les VLAN sont dans la running-config. Sur SW4 (client) : `Client`, même révision que SW1.

## 7. `show interfaces Ethernet0/2 switchport | include Mode|Negotiation` — SW3 (lien DTP figé)

```
Administrative Mode: trunk
Operational Mode: trunk
Negotiation of Trunking: Off                                               ► switchport nonegotiate : plus aucune trame DTP
```

Pendant le Lab 1.1 (`dynamic auto` des deux côtés) on lisait `Operational Mode: static access` : deux « auto » ne négocient jamais un trunk.

## 8. `show dtp interface Ethernet0/2` — SW3 (pendant le Lab 1.1, en dynamic desirable)

```
DTP information for Ethernet0/2:
  TOS/TAS/TNS:                              TRUNK/DESIRABLE/TRUNK           ► état opérationnel / administratif / négocié
  TOT/TAT/TNT:                              802.1Q/NEGOTIATE/802.1Q
  Neighbor address 1:                       AABBCC000420
  Hello timer expiration (sec/state):       12/RUNNING                     ► DTP toutes les 30 s
  Access timer expiration (sec/state):      never/STOPPED
  Negotiation timer expiration (sec/state): never/STOPPED
  Multidrop timer expiration (sec/state):   never/STOPPED
  FSM state:                                S6:TRUNK
```

## 9. Journal : erreurs classiques (Lab 2.6)

```
%EC-5-CANNOT_BUNDLE2: Et0/0 is not compatible with Po1 and will be suspended (vlan mask is different)      ► allowed vlan différent sur un membre
%EC-5-CANNOT_BUNDLE2: Et1/1 is not compatible with Et1/0 and will be suspended (trunk mode of Et1/1 is access, Et1/0 is trunk)
%EC-5-L3DONTBNDL2: Et1/2 suspended: LACP currently not enabled on the remote port.                          ► voisin sans LACP (mode on ou rien)
%EC-5-UNBUNDLE: Interface Et0/2 left the port-channel Po1
%EC-5-BUNDLE: Interface Et0/2 joined port-channel Po1
%LINEPROTO-5-UPDOWN: Line protocol on Interface Port-channel1, changed state to down                        ► min-links non atteint → Po1 tombe (flag M)
```

## 10. `show etherchannel load-balance` — SW1

```
EtherChannel Load-Balancing Configuration:
        src-dst-ip                                                          ► Lab 2.7 ; par défaut sur IOL : src-mac ou src-dst-mac selon l'image

EtherChannel Load-Balancing Addresses Used Per-Protocol:
Non-IP: Source XOR Destination MAC address
  IPv4: Source XOR Destination IP address
  IPv6: Source XOR Destination IP address
```

► Vers un routeur (Po10), toutes les trames ont la **même MAC de destination** : un hachage sur les MAC enverrait tout sur le même membre. Le hachage par IP (ou par ports L4) répartit mieux. Le résultat du hachage pour un flux donné : `test etherchannel load-balance interface Po1 ip 172.16.10.11 198.51.100.1` (selon l'image).
