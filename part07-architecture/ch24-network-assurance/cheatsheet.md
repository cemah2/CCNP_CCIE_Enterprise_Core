# Cheatsheet — Chapitre 24 : Network Assurance

## Diagnostic

```
ping 198.51.100.1 source Loopback0 size 1500 df-bit repeat 10
ping                                  ! mode étendu : sweep, DF, ToS, timeout…
traceroute 198.51.100.1 source Loopback0 probe 5 timeout 2 numeric
traceroute 198.51.100.1 port 500      ! port UDP de départ
```
`!` OK · `.` délai · `U` injoignable · `M` DF + MTU trop petit · `Q` source quench.

## Debug

```
no logging console
logging buffered 64000 debugging
access-list 100 permit ip host 172.16.10.11 host 198.51.100.1
debug ip packet 100 detail
debug interface Ethernet0/1           ! condition : seulement cette interface
debug ip ospf hello | adj
show debugging · show logging · undebug all
```

## Syslog

0 emergencies · 1 alerts · 2 critical · 3 errors · 4 warnings · 5 notifications · 6 informational · 7 debugging (un niveau inclut les plus graves).
```
logging host 192.168.250.10
logging trap informational
logging source-interface Loopback0
```

## SNMP

UDP 161 (Get/GetNext/GetBulk/Set) · UDP 162 (Trap, Inform acquitté). v1/v2c = communauté · v3 = noAuthNoPriv / authNoPriv / authPriv.
```
ip access-list standard SNMP-MGMT
 permit 192.168.250.10
snmp-server community NETCORP-RO RO SNMP-MGMT
snmp-server view V3-VIEW iso included
snmp-server group NETCORP-V3 v3 priv read V3-VIEW access SNMP-MGMT
snmp-server user noc NETCORP-V3 v3 auth sha <clé> priv aes 128 <clé>
snmp-server enable traps snmp linkdown linkup
snmp-server host 192.168.250.10 version 2c NETCORP-RO
show snmp community · show snmp group · show snmp user · show snmp host
```

## Flexible NetFlow

```
flow record R  →  match ipv4 source address … / collect counter bytes …
flow exporter E →  destination 192.168.250.10 / source Gi4 / transport udp 2055 / export-protocol netflow-v9
flow monitor M  →  record R / exporter E / cache timeout active 60
interface Gi1   →  ip flow monitor M input
show flow monitor M cache format table · show flow exporter E statistics · show flow interface Gi1
```
Traditionnel : `ip flow ingress`, `ip flow-export destination …`, `ip flow-top-talkers`.

## SPAN / RSPAN / ERSPAN

```
monitor session 1 source interface Ethernet0/1 both
monitor session 1 destination interface Ethernet0/3
vlan 900 / remote-span
monitor session 2 source interface Ethernet0/2 rx
monitor session 2 destination remote vlan 900       ! switch source
monitor session 1 source remote vlan 900            ! switch destination
monitor session 1 type erspan-source
 source interface Gi1 rx
 no shutdown
 destination
  erspan-id 100
  ip address 192.168.250.10
  origin ip address 192.168.250.1
show monitor session 1
```

## IP SLA

```
ip sla 1
 icmp-echo 10.255.255.5 source-interface Gi2
 frequency 5
ip sla schedule 1 life forever start-time now
ip sla 2 / udp-jitter 10.255.255.6 17000 …        ! cible : ip sla responder
ip sla 3 / http get http://10.255.255.5/
track 1 ip sla 1 reachability
ip route 0.0.0.0 0.0.0.0 10.4.5.5 track 1
show ip sla configuration · show ip sla statistics · show track 1
```

## Catalyst Center Assurance

Scores de santé · Network Time Travel · 360° client / équipement · problèmes + remédiation guidée (ML) · Path Trace · capteurs.
