# Chapitre 19 — Sorties de référence annotées

État : `lab/solutions/` (groupe de mobilité NETCORP entre WLC1 et WLC2, interface guest sur WLC2, WLAN 3 ancré sur WLC2, FT sur le WLAN 1).

---

## 1. `show mobility summary` — WLC1 (Lab 1.1)

```
Mobility Protocol Port........................... 16666                              ► contrôle de la mobilité (UDP)
Default Mobility Domain.......................... NETCORP                            ► saisi dans l'assistant (RF/Mobility group name)
Multicast Mode .................................. Disabled
Mobility Domain ID for 802.11r................... 0x8f5c
Mobility Keepalive Interval...................... 10
Mobility Keepalive Count......................... 3
Mobility Group Members Configured................ 2
Mobility Control Message DSCP Value.............. 48

Controllers configured in the Mobility Group
 MAC Address        IP Address       Group Name   Multicast IP  Status
 00:50:56:a1:21:01  172.16.99.21     NETCORP      0.0.0.0       Up                  ► soi-même
 00:50:56:a1:22:02  172.16.99.22     NETCORP      0.0.0.0       Up                  ► WLC2 : Up des deux côtés = MAC, IP et nom de groupe concordants
```

► États possibles : `Control and Data Path Down` (rien ne passe : IP/MAC fausses, pare-feu), `Control Path Down` (16666 bloqué), `Data Path Down` (EoIP/UDP 16667 bloqué), `Up`.

## 2. `mping` et `eping` — WLC1 (Lab 1.2)

```
(WLC1) >mping 172.16.99.22
Send count=3, Receive count=3 from 172.16.99.22                                     ► chemin de contrôle OK
(WLC1) >eping 172.16.99.22
Send count=3, Receive count=3 from 172.16.99.22                                     ► chemin de données (EoIP, protocole IP 97) OK
```

► `mping` OK + `eping` KO : un pare-feu entre les WLC laisse passer UDP 16666 mais pas le protocole 97 (ou UDP 16667) : les clients « roament » mais leur trafic est perdu après un roaming L3 / vers l'ancre.

## 3. `show interface summary` — WLC2 (Lab 1.3)

```
 Interface Name   Port Vlan Id  IP Address      Type    Ap Mgr Guest
 corp             1    50       172.16.50.22    Dynamic No     No
 guest            1    40       172.16.40.22    Dynamic No     No                   ► le VLAN invité n'existe QUE sur l'ancre
 management       1    99       172.16.99.22    Static  Yes    No
```

## 4. `show mobility anchor` — WLC1 puis WLC2 (Lab 2.1)

```
(WLC1) >show mobility anchor
Mobility Anchor Export List
 WLAN ID     IP Address            Status
 3           172.16.99.22          UP                                                ► WLC1 (étranger) exporte les clients du WLAN 3 vers WLC2

(WLC2) >show mobility anchor
Mobility Anchor Export List
 WLAN ID     IP Address            Status
 3           172.16.99.22          UP                                                ► l'ancre s'ancre sur elle-même (sinon elle réexporterait)
```

```
(WLC1) >show wlan 3
...
Interface........................................ management                        ► sans importance côté étranger : tout part dans le tunnel
Mobility Anchor List
 WLAN ID     IP Address            Status
 3           172.16.99.22          Up
```

## 5. `show client detail <mac>` — ce qu'un invité ancré montrerait

```
(WLC1) >show client detail 00:11:22:33:44:55
Client MAC Address............................... 00:11:22:33:44:55
AP Name.......................................... AP-HQ-01                            ► attaché physiquement à WLC1 (point of attachment)
Wireless LAN Id.................................. 3
Mobility State................................... Export Foreign                      ► WLC1 = étranger exportateur
Mobility Anchor IP Address....................... 172.16.99.22
IP Address....................................... 172.16.40.112                       ► adresse du pool WIFI-GUEST : fournie via l'ancre
Mobility Move Count.............................. 0

(WLC2) >show client detail 00:11:22:33:44:55
AP Name.......................................... N/A                                 ► pas d'AP ici : le client arrive par le tunnel
Mobility State................................... Export Anchor                       ► WLC2 = ancre (point of presence)
Mobility Foreign IP Address...................... 172.16.99.21
Interface........................................ guest
VLAN............................................. 40
```

## 6. `show wlan 1` — après FT (Lab 2.2)

```
Security
   Wi-Fi Protected Access (WPA/WPA2)............. Enabled
      WPA2 (RSN IE)............................... Enabled
         AES Cipher Suite......................... Enabled
      Auth Key Management
         802.1x................................... Enabled
         PSK...................................... Disabled
         FT-1X(802.11r)........................... Enabled                            ► akm ft 802.1x
         FT-PSK(802.11r).......................... Disabled
   FT Support....................................... Enabled                          ► config wlan security ft enable 1
      FT Reassociation Timeout..................... 20
      FT Over-The-DS mode.......................... Enabled                            ► le client prépare la clé via l'AP courant (sinon over-the-air)
```

► Roaming rapide : avec FT, la réassociation au nouvel AP contient déjà les éléments de clé (PMK-R1) ; pas de nouvel échange EAP ni de 4-way handshake complet. Un client sans 802.11r peut refuser un SSID FT « pur » : mode adaptatif ou SSID séparé.

## 7. Journal de mobilité — `debug mobility handoff enable` (extrait, roaming L2)

```
*mmMaListen: 00:11:22:33:44:55 Mobility packet received from 172.16.99.22, port 16666   ► MobileAnnounce : « ce client est-il chez quelqu'un ? »
*mmMaListen: 00:11:22:33:44:55 Received Handoff Request from 172.16.99.22              ► WLC2 demande le transfert
*mmMaListen: 00:11:22:33:44:55 Sending Handoff Reply, client moves to 172.16.99.22     ► WLC1 cède : roaming L2 (même VLAN), pas de tunnel
```
