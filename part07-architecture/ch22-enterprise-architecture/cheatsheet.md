# Cheatsheet — Chapitre 22 : Enterprise Network Architecture

## Couches et designs

| Couche | Rôle |
|---|---|
| Accès | terminaux, VLAN, PoE, sécurité, 802.1X, confiance QoS |
| Distribution | agrégation par paires, frontière L2/L3, FHRP, racine STP, résumé |
| Cœur | dorsale rapide entre blocs ; évite le maillage N × (N − 1) |

Deux niveaux = cœur replié (petit campus). Trois niveaux = plus de deux paires de distribution, plusieurs bâtiments. Blocs : WAN, Internet, data center (leaf–spine, est–ouest), services (WLC, ISE, CUCM).

## Bloc d'accès

| Option | STP | FHRP | Uplinks | VLAN étendu |
|---|---|---|---|---|
| L2 sans boucle | rien à bloquer | oui | tous (pair/impair) | non |
| L2 en boucle | bloque | oui | la moitié | oui |
| Routé | non | non | tous (ECMP) | non |
| Simplifié (VSS, SWV, StackWise + MEC / cross-stack) | filet | non | tous | oui |
| SD-Access | non | anycast GW | tous | oui (overlay) |

## Haute disponibilité

SSO (config + état L2 recopiés) · NSF (FIB recopiée, non configurable) · **GR** RFC 4724 (voisins *GR-aware* = helpers) · **NSR** (tout interne, voisins non informés, plus de CPU) · NSR + GR à grande échelle. BFD, UDLD, FHRP.

## Commandes du lab

```
spanning-tree vlan 10 priority 24576          ! racine = HSRP actif
interface Vlan10
 standby version 2
 standby 10 ip 172.16.10.254
 standby 10 priority 110
 standby 10 preempt
 standby 10 timers msec 250 msec 750
 standby 10 track 1 decrement 20
track 1 interface Ethernet0/0 line-protocol
interface Ethernet0/0
 no switchport
 ip ospf network point-to-point
 bfd interval 100 min_rx 100 multiplier 3
 ip ospf bfd
router ospf 1
 area 1 range 172.16.112.0 255.255.254.0     ! sur chaque ABR
 nsf ietf                                      ! = Graceful Restart
show standby brief · show spanning-tree vlan 10 · show ip route ospf · show bfd neighbors · show ip ospf · show redundancy
```
