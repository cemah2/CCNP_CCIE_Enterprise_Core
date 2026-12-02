# Chapitre 24 — Sorties de référence annotées

État : `lab/solutions/` (syslog et SNMP vers la toolbox, FNF sur R4, SPAN/RSPAN sur SW1-SW2, ERSPAN sur R4, IP SLA + suivi de la route par défaut).

---

## 1. `ping` étendu et `traceroute` — R1 (Lab 1.1)

```
R1# ping 198.51.100.1 source Loopback0 size 1500 df-bit repeat 5
Type escape sequence to abort.
Sending 5, 1500-byte ICMP Echos to 198.51.100.1, timeout is 2 seconds:
Packet sent with a source address of 10.255.255.1
Packet sent with the DF bit set
!!!!!                                                                              ► ! = réponse · . = délai expiré · U = unreachable · M = could not fragment (DF) · Q = source quench · ? = type inconnu
Success rate is 100 percent (5/5), round-trip min/avg/max = 1/1/2 ms
```

```
R1# traceroute 198.51.100.1 source Loopback0 probe 5 timeout 2 numeric
  1 10.1.4.4 1 msec 1 msec 0 msec 1 msec 0 msec                                   ► 5 sondes par saut (probe 5) ; numeric = pas de DNS
  2 10.4.5.5 1 msec 1 msec 1 msec 1 msec 1 msec                                   ► R5 = FAI primaire (route par défaut via 10.4.5.5)
```

► traceroute IOS envoie des sondes **UDP** (port > 33434) avec TTL croissant ; les routeurs répondent *ICMP TTL exceeded*, la destination *port unreachable*. Un `*` = pas de réponse dans le délai (ICMP filtré ou rate-limité), `!H` = host unreachable, `!A` = administrativement interdit (ACL).

## 2. `debug` ciblé et conditionnel — R1 (Lab 1.2)

```
R1# show debugging
Condition 1: interface Et0/1 (1 flags triggered)                                   ► debug interface Ethernet0/1 : la condition
        Flags: Et0/1
IP routing:
  OSPF hello debugging is on                                                       ► seul ce qui passe par Et0/1 sera affiché
R1#
*Dec  2 10:40:12.117: OSPF-1 HELLO Et0/1: Rcv hello from 10.255.255.4 area 0 10.1.4.4
*Dec  2 10:40:15.003: OSPF-1 HELLO Et0/1: Send hello to 224.0.0.5 area 0 from 10.1.4.1
```

```
R1# debug ip packet 100 detail
IP packet debugging is on (detailed) for access list 100                           ► ACL 100 = uniquement 172.16.10.11 ↔ 198.51.100.1
*Dec  2 10:42:01.880: IP: s=172.16.10.11 (Ethernet0/0.10), d=198.51.100.1 (Ethernet0/1), g=10.1.4.4, len 100, forward
    ICMP type=8, code=0                                                            ► visible seulement parce que le paquet est traité par le CPU (process switching) : en CEF, debug ip packet ne voit RIEN du transit
```

► Règles de survie : `logging buffered` + `no logging console` (ou `logging console` à un niveau bas) avant tout debug ; toujours une ACL ou une condition ; `undebug all` à la fin ; `terminal monitor` en SSH. `debug condition` évite d'inonder le routeur sur un équipement chargé.

## 3. `show logging` — R4 (Lab 1.3)

```
Syslog logging: enabled (0 messages dropped, 3 messages rate-limited, 0 flushes, 0 overruns, xml disabled, filtering disabled)
    Console logging: level debugging, 212 messages logged, xml disabled, filtering disabled
    Monitor logging: level debugging, 0 messages logged, xml disabled, filtering disabled
    Buffer logging:  level debugging, 212 messages logged, xml disabled, filtering disabled     ► logging buffered 64000 debugging (niveau 7)
    ...
    Trap logging: level informational, 198 message lines logged                               ► logging trap informational (niveau 6) : ce qui part vers le serveur
        Logging to 192.168.250.10  (udp port 514, audit disabled, link up), 198 message lines logged, 0 message lines rate-limited, ...
        Logging Source-Interface:       VRF Name:
        Loopback0                                                                                ► logging source-interface Loopback0

Log Buffer (64000 bytes):
*Dec  2 10:50:33.201: %LINK-5-CHANGED: Interface GigabitEthernet2, changed state to administratively down   ► %FACILITY-SÉVÉRITÉ-MNEMONIC : texte
*Dec  2 10:50:34.201: %LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet2, changed state to down
```

► Sévérités : 0 emergencies, 1 alerts, 2 critical, 3 errors, 4 warnings, 5 notifications, 6 informational, 7 debugging. « Niveau 6 » = tout ce qui est ≤ 6. Un message de debug (7) n'atteint jamais le serveur configuré en `trap informational`. `service timestamps log datetime msec localtime` rend les horodatages exploitables ; NTP (chapitre 15) les rend comparables entre équipements.

## 4. `show snmp` et `show snmp user` — R4 (Lab 1.4)

```
Chassis: 9XXXXXXXXXX
2143 SNMP packets input
    0 Bad SNMP version errors
    5 Unknown community name                                                       ► 5 tentatives avec une mauvaise communauté (ou hors ACL) : ticket T1
    0 Illegal operation for community name supplied
    0 Encoding errors
    2102 Number of requested variables
    ...
2138 SNMP packets output
    ...
    36 Trap PDUs                                                                   ► traps émis (linkdown/linkup/config)
SNMP global trap: enabled
SNMP logging: enabled
    Logging to 192.168.250.10.162, 0/10, 36 sent, 0 dropped.                       ► destination, port 162
```

```
User name: noc
Engine ID: 800000090300AABBCC000400
storage-type: nonvolatile        active
Authentication Protocol: SHA                                                        ► v3 authPriv : SHA pour l'authentification…
Privacy Protocol: AES128                                                            ► … AES 128 pour le chiffrement
Group-name: NETCORP-V3
```

► L'utilisateur v3 n'apparaît **pas** dans `show running-config` (il est lié à l'engine ID). Les niveaux v3 : `noauth`, `auth`, `priv`. En v2c, la communauté circule en clair : l'ACL est le minimum.

## 5. `show flow monitor NETCORP-MON cache format table` — R4 (Lab 2.1)

```
  Cache type:                               Normal (Platform cache)
  Cache size:                                10000
  Current entries:                               6
  High Watermark:                               14
  Flows added:                                 412
  Flows aged:                                  406
    - Active timeout      (    60 secs)         31                                 ► cache timeout active 60 : les flux longs sont exportés toutes les 60 s
    - Inactive timeout    (    15 secs)        375

IPV4 SRC ADDR    IPV4 DST ADDR    TRNS SRC PORT  TRNS DST PORT  INTF INPUT   IP PROT      bytes      pkts   ► les CLÉS (match) puis les compteurs (collect)
===============  ===============  =============  =============  ===========  =======  =========  ========
172.16.10.11     198.51.100.1                 0           2048  Gi1                1      10200       100   ► ICMP : « port » dst 2048 = type 8 code 0
198.51.100.1     172.16.10.11                 0              0  Gi2                1      10200       100   ► le flux retour est un AUTRE flux (clés différentes)
172.16.10.11     198.51.100.1             52011             80  Gi1                6      48210        66
```

► Un flux = un ensemble unique de **clés** (`match`). Les champs `collect` sont additionnés. Trois objets FNF : *record* (quoi mesurer), *exporter* (vers où, v9/IPFIX, port 2055), *monitor* (record + exporter + cache, appliqué sur une interface dans un sens). `show flow exporter NETCORP-EXP statistics` : `Packets sent`, et `Template` exportés (v9 envoie des gabarits avant les données : W4).

## 6. `show monitor session all` — SW1 et SW2 (Lab 2.2)

```
SW1
Session 1
---------
Type                   : Local Session
Source Ports           :
    Both               : Et0/1                                                      ► PC1, deux sens
Destination Ports      : Et0/3                                                      ► SNIF1 ; le port destination n'apprend plus de MAC et ne transmet plus rien d'autre
    Encapsulation      : Native
          Ingress      : Disabled

Session 2
---------
Type                   : Remote Source Session                                      ► RSPAN côté source
Source Ports           :
    RX Only            : Et0/2
Dest RSPAN VLAN        : 900                                                        ► le VLAN remote-span, autorisé sur le trunk
```

```
SW2
Session 1
---------
Type                   : Remote Destination Session                                 ► RSPAN côté destination
Source RSPAN VLAN      : 900
Destination Ports      : Et0/3
```

► Limites classiques : un port ne peut être destination que d'une session ; la destination ne reçoit pas les BPDU/CDP par défaut ; le VLAN RSPAN doit être `remote-span` sur **tous** les switchs du chemin et sans hôte (l'apprentissage MAC y est désactivé). Ticket T4 : VLAN 900 absent de la liste `allowed` du trunk.

## 7. `show monitor session 1` — R4 (ERSPAN, Lab 2.3)

```
Session 1
---------
Type                   : ERSPAN Source Session
Status                 : Admin Enabled                                             ► no shutdown dans la session
Source Ports           :
    RX Only            : Gi1
Destination IP Address : 192.168.250.10                                            ► la toolbox : routable, à travers n'importe quel réseau L3
Origin IP Address      : 192.168.250.1
ERSPAN ID              : 100                                                       ► identifie la session chez le collecteur
Filter                 : none
```

Sur la toolbox, Wireshark lit : `IP 192.168.250.1 → 192.168.250.10 | GRE (proto 47, type 0x88BE) | ERSPAN (ID 100) | Ethernet | IP 172.16.10.11 → … | ICMP`. ERSPAN = SPAN encapsulé GRE : le seul des trois qui traverse un routeur.

## 8. `show ip sla statistics` et `show track 1` — R4 (Lab 2.4)

```
IPSLAs Latest Operation Statistics

IPSLA operation id: 1
        Latest RTT: 1 milliseconds
Latest operation start time: 10:58:05 UTC Tue Dec 2 2026
Latest operation return code: OK                                                   ► OK / Timeout / No connection…
Number of successes: 118
Number of failures: 2                                                              ► la coupure de R5 du test
Operation time to live: Forever                                                    ► schedule … life forever start-time now

IPSLA operation id: 2
Type of operation: udp-jitter
        Latest RTT: 2 milliseconds
Latest operation start time: 10:58:10 UTC Tue Dec 2 2026
Latest operation return code: OK
RTT Values:
        Number Of RTT: 10               RTT Min/Avg/Max: 1/1/3 milliseconds
Latency one-way time:
        Number of Latency one-way Samples: 0                                      ► 0 sans horloges synchronisées (NTP !)
Jitter Time:
        Number of SD Jitter Samples: 9  Number of DS Jitter Samples: 9
        Source to Destination Jitter Min/Avg/Max: 0/1/2 milliseconds             ► SD = source → destination, DS = retour ; exige « ip sla responder » sur R6
Packet Loss Values:
        Loss Source to Destination: 0
```

```
Track 1
  IP SLA 1 reachability
  Reachability is Up                                                               ► Down après « delay down 5 » : la statique liée disparaît, la flottante (AD 250) via R6 prend le relais
    2 changes, last change 00:05:40
  Delay up 10 secs, down 5 secs
  Tracked by:
    Static IP Routing 0                                                            ► ip route 0.0.0.0 0.0.0.0 10.4.5.5 track 1
```

► Bascule mesurée : fréquence de la sonde (5 s) + délai down (5 s) ≈ 5 à 10 s. Au retour : succès + délai up 10 s. L'opération HTTP (op. 3) mesure DNS + connexion + transaction ; elle échoue si R5 n'a pas de serveur HTTP (`ip http server`), ce qui est en soi une information.

## 9. Journal de la bascule IP SLA (Lab 2.4, étape 3)

```
%TRACK-6-STATE: 1 ip sla 1 reachability Up -> Down                                 ► 5 s après la première sonde en échec
R4# show ip route 0.0.0.0
Routing entry for 0.0.0.0/0, supernet
  Known via "static", distance 250, metric 0, candidate default path                ► la flottante via R6
  Routing Descriptor Blocks:
  * 10.4.6.6
```

► Sans IP SLA, la statique vers 10.4.5.5 resterait (l'interface Gi2 reste up) et Internet serait coupé : c'est la réponse au défi D1 du chapitre 6.
