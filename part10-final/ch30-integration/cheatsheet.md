# Cheatsheet — Chapitre 30 : intégration NetCorp et examens blancs

## Ordre de construction (et de dépannage)

| Journée | Couche | Commandes de vérification |
|---|---|---|
| J1 | VLAN, trunks, Po1, STP | `show vlan brief` · `show interfaces trunk` · `show etherchannel summary` · `show spanning-tree vlan N` |
| J2 | SVI, HSRP, OSPF | `show standby brief` · `show ip ospf neighbor` · `show ip route ospf` |
| J3 | BGP, NAT | `show ip bgp summary` · `show ip bgp 0.0.0.0` · `show ip nat translations` · `show ip nat statistics` |
| J4 | GRE/IPsec | `show crypto isakmp sa` · `show crypto ipsec sa` · `show interfaces Tunnel0` · `show ip route <dest. du tunnel>` |
| J5 | NTP, SSH | `show ntp status` · `show ntp associations` · `show ip ssh` |

## Gabarits

```
! HSRP aligné sur STP, avec suivi
spanning-tree vlan 10 priority 24576
track 1 interface Ethernet0/3 line-protocol
interface Vlan10
 standby version 2
 standby 10 ip 172.16.10.254
 standby 10 priority 110
 standby 10 preempt
 standby 10 track 1 decrement 20

! BGP double FAI
ip route 203.0.113.0 255.255.255.0 Null0
ip prefix-list NETCORP-OUT seq 5 permit 203.0.113.0/24
route-map ISP1-IN permit 10 / set local-preference 200
route-map ISP2-OUT permit 10 / match ip address prefix-list NETCORP-OUT / set as-path prepend 65001 65001
router bgp 65001
 address-family ipv4
  network 203.0.113.0 mask 255.255.255.0
  neighbor 100.64.1.2 route-map ISP1-IN in
  neighbor 100.64.2.2 route-map ISP2-OUT out
router ospf 1 / default-information originate

! PAT
ip nat pool PUBLIC 203.0.113.1 203.0.113.1 prefix-length 24
ip nat inside source list NAT-INSIDE pool PUBLIC overload

! GRE over IPsec
crypto isakmp policy 10 / encryption aes 256 / hash sha256 / authentication pre-share / group 14
crypto isakmp key <clé> address <pair>
crypto ipsec transform-set TS-GRE esp-aes 256 esp-sha256-hmac / mode transport
crypto ipsec profile PROF-GRE / set transform-set TS-GRE
interface Tunnel0 / tunnel source e0/2 / tunnel destination <pair> / tunnel protection ipsec profile PROF-GRE
 ip mtu 1400 / ip tcp adjust-mss 1360
```

## Pièges classiques

| Symptôme | Cause fréquente |
|---|---|
| Trunk up mais un VLAN ne passe pas | `allowed vlan`, VLAN absent de la base, natif différent |
| Po1 down, ports `(I)` ou `(s)` | modes incompatibles (`on` contre LACP), paramètres différents entre membres |
| HSRP actif sur les deux distributions | Hello non reçus : VLAN absent d'un trunk, groupe ou version différents |
| Route par défaut absente du campus | `default-information originate` sans route par défaut dans la table (sessions BGP down) |
| Internet KO, BGP OK | rôles `ip nat inside/outside`, ACL de NAT, préfixe public non annoncé |
| Tunnel up/up mais rien ne passe | IPsec (clé, policy, transform set) : GRE ne surveille rien sans keepalive |
| Tunnel qui oscille, « recursive routing » | destination du tunnel apprise par le tunnel |

## Examens blancs

```
cd part10-final/ch30-integration/examens
python3 examen.py [--n 50] [--minutes 60] [--domaine 1-6] [--revision] [--seed N]
```

Poids v1.2 : D1 Architecture 15 · D2 Virtualisation 10 · D3 Infrastructure 30 · D4 Assurance 10 · D5 Sécurité 20 · D6 Automatisation et IA 15. Environ une minute par question ; objectif du workbook : 80 % sans domaine sous 70 %.
