# Chapitre 18 — Sorties de référence annotées

État : `lab/solutions/` (R1 avec DHCP/DNS/NTP, WLC1/WLC2 AireOS après l'assistant, interfaces dynamiques, WLAN 1-2, groupe AP-HQ). Les vWLC n'ont pas d'AP réel : les sorties « AP » sont celles que tu verrais avec un AP physique joint.

---

## 1. `show sysinfo` et `show interface summary` — WLC1 (Lab 1.1)

```
Manufacturer's Name.............................. Cisco Systems Inc.
Product Name..................................... Cisco Controller
Product Version.................................. 8.10.190.0
System Name...................................... WLC1
IP Address....................................... 172.16.99.21                      ► interface de management
System Time...................................... Tue Dec  2 10:12:04 2026
Configured Country............................... FR  - France                      ► détermine les canaux et puissances autorisés
Maximum number of APs supported.................. 200
Number of Active Clients......................... 0
```

```
 Interface Name   Port Vlan Id  IP Address      Type    Ap Mgr Guest
 ---------------- ---- -------- --------------- ------- ------ -----
 corp             1    50       172.16.50.21    Dynamic No     No                   ► interface dynamique du Lab 1.4 (WLAN ↔ VLAN 50)
 management       1    99       172.16.99.21    Static  Yes    No                   ► Ap Mgr = Yes : CAPWAP se termine ici
 service-port     N/A  N/A      192.168.255.21  Static  No     No                   ► hors bande, sous-réseau distinct
 virtual          N/A  N/A      192.0.2.1       Static  No     No                   ► non routée : relais DHCP, WebAuth, mobilité
```

## 2. `show ip dhcp pool AP-MGMT` et `show hosts` — R1 (Labs 1.2, 1.3)

```
Pool AP-MGMT :
 Utilization mark (high/low)    : 100 / 0
 Subnet size (first/next)       : 0 / 0
 Total addresses                : 254
 Leased addresses               : 0
 Excluded addresses             : 156
 Pending event                  : none
 1 subnet is currently in the pool :
 Current index        IP address range                    Leased/Excluded/Total
 172.16.99.100        172.16.99.1      - 172.16.99.254     0     / 156     / 254   ► plage utile .100-.199
```

```
R1# show running-config | section ip dhcp pool AP-MGMT
ip dhcp pool AP-MGMT
 network 172.16.99.0 255.255.255.0
 default-router 172.16.99.254
 dns-server 172.16.99.254
 domain-name netcorp.local
 option 43 hex f108.ac10.6315.ac10.6316                                            ► f1 = type, 08 = 2 adresses × 4 octets, ac106315 = 172.16.99.21, ac106316 = .22
```

```
R1# show hosts
Host                      Port  Flags      Age Type   Address(es)
CISCO-CAPWAP-CONTROLLER.netcorp.local
                          None  (perm, OK)  0   IP    172.16.99.21                  ► découverte DNS : l'AP demande ce nom dans son domaine DHCP
                                                      172.16.99.22
```

## 3. `show time` — WLC1 (Lab 1.3)

```
Time............................................. Tue Dec  2 10:20:31 2026
Timezone delta................................... 0:0
NTP Servers
    NTP Polling Interval.........................     3600
     Index     NTP Key Index     NTP Server     NTP Msg Auth Status
    -------  ---------------------------------------------------------
       1              0          172.16.99.254     AUTH DISABLED              ► ntp master 3 sur R1 ; l'heure compte pour les certificats CAPWAP/DTLS
```

## 4. `show interface detailed corp` — WLC1 (Lab 1.4)

```
Interface Name................................... corp
MAC Address...................................... 00:50:56:xx:xx:xx
IP Address....................................... 172.16.50.21
IP Netmask....................................... 255.255.255.0
IP Gateway....................................... 172.16.50.254
VLAN............................................. 50                                ► tagué sur le port 1 : SW1 doit l'autoriser sur le trunk
Physical Port.................................... 1
Primary DHCP Server.............................. 172.16.50.254                     ► les DHCP des clients du WLAN sont relayés vers R1
Secondary DHCP Server............................ Unconfigured
DHCP Option 82................................... Disabled
```

## 5. `show wlan summary` et `show wlan 1` — WLC1 (Lab 2.1)

```
Number of WLANs.................................. 2
WLAN ID  WLAN Profile Name / SSID               Status    Interface Name
-------  -------------------------------------  --------  --------------------
1        NETCORP-CORP / NETCORP-CORP            Enabled   corp                      ► rattaché à corp (il fallait désactiver le WLAN pour changer)
2        NETCORP-DEVICES / NETCORP-DEVICES      Enabled   corp
```

```
WLAN Identifier.................................. 1
Profile Name..................................... NETCORP-CORP
Network Name (SSID).............................. NETCORP-CORP
Status........................................... Enabled
Broadcast SSID................................... Enabled
Interface........................................ corp
Security
   802.11 Authentication:........................ Open System
   Wi-Fi Protected Access (WPA/WPA2)............. Enabled
      WPA2 (RSN IE)............................... Enabled
         AES Cipher Suite......................... Enabled
      Auth Key Management
         802.1x................................... Enabled                          ► WPA2-Enterprise sans serveur RADIUS pour l'instant → chapitre 20
```

## 6. `show advanced timers` et `show advanced backup-controller` — WLC1 (Lab 2.2)

```
Authentication Response Timeout (seconds)........ 10
Rogue Entry Timeout (seconds).................... 1200
AP Heart Beat Timeout (seconds).................. 10                                ► défaut 30 : détection plus rapide d'un WLC perdu
AP Discovery Timeout (seconds)................... 10
AP Local mode Fast Heartbeat (seconds)........... 3                                 ► fast heartbeat local
AP flexconnect mode Fast Heartbeat (seconds)..... disable
```

```
AP primary Backup Controller .................... WLC2 172.16.99.22                 ► secours global ; par AP : config ap primary-base / secondary-base
AP secondary Backup Controller ..................  0.0.0.0
```

## 7. `show wlan apgroups` et `show rf-profile summary` — WLC1 (Lab 2.3)

```
Site Name........................................ AP-HQ
Site Description................................. <none>
NAS-identifier................................... WLC1
...
WLAN ID          Interface          Network Admission Control          Radio Policy
-------          -----------        --------------------------         ------------
 1               corp               Disabled                           None          ► WLAN ↔ interface pour CE groupe d'AP (≈ policy tag 9800)
 2               corp               Disabled                           None
RF Profile
----------
2.4 GHz band..................................... <none>
5 GHz band....................................... RF-HQ-5G                          ► ≈ RF tag 9800
```

```
Number of RF Profiles............................ 1
Out Of Box State................................. Disabled
RF Profile Name                Band     Description                        Applied
------------------------------ -------- ---------------------------------- -------
RF-HQ-5G                       5 GHz                                       Yes
```

## 8. Ce qu'un AP réel montrerait — `show ap join stats summary all` et `show ap summary`

```
Number of APs.................................... 1
Base Mac             AP EthernetMac       AP Name            IP Address      Status
00:1a:2b:3c:4d:50    00:1a:2b:3c:4d:50    AP-HQ-01           172.16.99.101   Joined    ► adresse du pool AP-MGMT
```

```
Is the AP currently connected to controller................ Yes
Time at which the AP joined this controller last time...... Dec 02 10:31:40.112
Type of error that occurred last........................... None
Discovery phase statistics
- Discovery requests received.............................. 2
- Successful discovery responses sent...................... 2
Join phase statistics
- Join requests received................................... 1
- Successful join responses sent........................... 1
Configuration phase statistics
- Configuration requests received.......................... 2
- Successful configuration responses sent.................. 2
```

► Lecture en dépannage : des *Discovery requests* sans *Join* = problème de certificat/heure/DTLS ; aucune *Discovery* = option 43/DNS/routage ; une erreur « image » = version incompatible (chapitre 21).
