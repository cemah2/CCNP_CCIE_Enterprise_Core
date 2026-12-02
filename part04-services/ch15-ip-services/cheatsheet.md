# Cheatsheet — Chapitre 15 : IP Services

## NTP

```
ntp master 1                                     ! source de référence simulée (strate 1)
ntp server 10.255.255.3 [prefer] [source Loopback0]
ntp peer 10.255.255.2 [source Loopback0]
```

| Repère | Valeur |
|---|---|
| Transport | UDP 123 (port source dynamique côté client) |
| Strate | 1 = reliée à la référence ; client = strate du serveur + 1 ; max 15 |
| Choix du serveur | la plus petite strate (`prefer` pour départager) |
| Pair | client et serveur à la fois, les horloges se rapprochent |
| Vérification | `show ntp status` (synchronized, stratum, reference) · `show ntp associations` (`*` sys.peer, `~` configuré, `+` candidat) |

## PTP (IEEE 1588)

PTPv2 (1588-2008) incompatible avec PTPv1 · horloges : grand maître, ordinaire, frontière (boundary, requise pour le PTP par port), transparente · Event : Sync, Delay_Request, Pdelay_Request, Pdelay_Response · General : Announce, Follow_Up, Delay_Response, Pdelay_Response_Follow_Up, Management, Signaling · `ptp mode boundary` · `show ptp clock` · `show ptp port`.

## Suivi d'objets

```
track 1 interface Ethernet0/1 line-protocol
track 2 ip route 0.0.0.0/0 reachability
show track
```

## FHRP

```
interface Ethernet0/0.10                          ! HSRP
 standby version 2
 standby 10 ip 172.16.10.254
 standby 10 priority 110
 standby 10 preempt
 standby 10 track 1 decrement 20
 standby 10 timers msec 250 msec 750
!
fhrp version vrrp v3                              ! VRRPv3
interface Ethernet0/0.20
 vrrp 20 address-family ipv4
  address 172.16.20.254 primary
  priority 110
  track 1 decrement 20
!
interface Vlan30                                  ! GLBP
 glbp 30 ip 172.16.30.254
 glbp 30 preempt
 glbp 30 priority 110
 glbp 30 load-balancing weighted
 glbp 30 weighting 80
```

| | HSRPv1 | HSRPv2 | VRRP | GLBP |
|---|---|---|---|---|
| Multicast | 224.0.0.2 | 224.0.0.102 | 224.0.0.18 | 224.0.0.102 |
| MAC | 0000.0C07.ACxx | 0000.0C9F.Fxxx | 0000.5E00.01xx | une par AVF |
| Préemption par défaut | non | non | **oui** | non |
| Rôles | active/standby | idem | master/backup | AVG + 4 AVF |

Vérification : `show standby [brief]` · `show vrrp [brief]` · `show glbp [brief]`.

## NAT

```
interface Ethernet0/0
 ip nat inside
interface Ethernet0/2
 ip nat outside
!
ip nat inside source static 172.16.10.11 203.0.113.80                 ! statique inside
ip nat outside source static 198.51.100.1 172.16.99.1 add-route      ! statique outside
ip access-list standard ACL-NAT
 permit 172.16.0.0 0.0.255.255
ip nat pool POOL 203.0.113.2 203.0.113.3 prefix-length 29
ip nat inside source list ACL-NAT pool POOL                           ! dynamique
ip nat inside source list ACL-NAT interface Ethernet0/2 overload      ! PAT
ip nat translation timeout 3600
```

| Terme | Sens |
|---|---|
| Inside local | adresse réelle de l'hôte interne |
| Inside global | adresse qui le représente à l'extérieur |
| Outside local | adresse de l'hôte externe vue de l'intérieur |
| Outside global | adresse réelle de l'hôte externe |

`show ip nat translations` · `show ip nat statistics` · `clear ip nat translation *` · `debug ip nat` · délai par défaut des traductions dynamiques : 24 h.
