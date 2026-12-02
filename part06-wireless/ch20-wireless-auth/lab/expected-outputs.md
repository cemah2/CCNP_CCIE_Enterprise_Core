# Chapitre 20 — Sorties de référence annotées

État : `lab/solutions/` (ISE avec WLC1/WLC2 déclarés et l'utilisateur alice ; WLAN 1 WPA2-Enterprise, WLAN 2 WPA2-PSK, WLAN 3 ouvert + WebAuth, invité guest1 sur l'ancre).

---

## 1. `show wlan summary` — WLC1 (Lab 1.1, après tous les labs)

```
WLAN ID  WLAN Profile Name / SSID               Status    Interface Name   PMIPv6 Mobility
-------  -------------------------------------  --------  --------------   ---------------
1        NETCORP-CORP / NETCORP-CORP            Enabled   corp             none            ► [WPA2][Auth(802.1X)]
2        NETCORP-DEVICES / NETCORP-DEVICES      Enabled   corp             none            ► [WPA2][Auth(PSK)]
3        NETCORP-GUEST / NETCORP-GUEST          Enabled   management       none            ► ouvert + Web-Auth, ancré sur WLC2
```

## 2. `show radius summary` — WLC1 (Lab 1.3)

```
Vendor Id Backward Compatibility................. Disabled
Call Station Id Case............................. lower
Call Station Id Type............................. AP's Radio MAC Address:SSID
Aggressive Failover.............................. Enabled
Keywrap.......................................... Disabled
Fallback Test:
    Test Mode.................................... Off
Authentication Servers
Idx  Type  Server Address    Port    State     Tout  MgmtTout  RFC3576  IPSec
---  ----  ----------------  ------  --------  ----  --------  -------  ------
1    NM    172.16.30.10      1812    Enabled   2     2         Enabled  Disabled        ► 1812 auth ; RFC3576 = CoA acceptée
Accounting Servers
1    N     172.16.30.10      1813    Enabled   2     2         N/A      Disabled        ► 1813 acct
```

## 3. `show wlan 1` — WLC1 (Lab 1.4)

```
Radius Servers
   Authentication................................ 172.16.30.10 1812                      ► radius_server auth add 1 1 : index 1 du serveur
   Accounting.................................... 172.16.30.10 1813
   Interim Update................................ Disabled
Security
   802.11 Authentication:........................ Open System                              ► l'authentification 802.11 reste « open » : 802.1X vient APRÈS l'association
   Wi-Fi Protected Access (WPA/WPA2)............. Enabled
      WPA2 (RSN IE)............................... Enabled
         AES Cipher Suite......................... Enabled
      Auth Key Management
         802.1x................................... Enabled                                  ► WPA2-Enterprise
         PSK...................................... Disabled
   Web Based Authentication...................... Disabled
```

## 4. `test aaa radius …` et `test aaa show radius` — WLC1 (Lab 1.4)

```
(WLC1) >test aaa radius username alice password NetCorpAlice1 wlan-id 1
Radius Test Request
  Wlan-id........................................ 1
  ApGroup Name................................... none
  Attributes                     Values
  ----------                     ------
  User-Name                      alice
  Called-Station-Id              00-00-00-00-00-00:NETCORP-CORP
  Calling-Station-Id             00-11-22-33-44-55
  Nas-Port                       0x0000000d (13)
  Nas-Ip-Address                 172.16.99.21                                              ► doit correspondre au Network Device déclaré dans ISE
  NAS-Identifier                 WLC1
  Airespace / WLAN-Identifier    0x00000001 (1)
  Service-Type                   0x00000008 (8)
  Framed-MTU                     0x00000514 (1300)
  Nas-Port-Type                  0x00000013 (19)                                           ► 19 = Wireless-802.11
  Cisco / Audit-Session-Id       15630aac0000000a3e45a6f1
test radius auth request successfully sent. Execute 'test aaa show radius' for response

(WLC1) >test aaa show radius
Radius Test Request
  Wlan-id........................................ 1
Radius Test Response
Radius Server            Retry Status
-------------            ----- ------
172.16.30.10             1     Success                                                    ► Access-Accept
Authentication Response:
  Result Code: Success
  Attributes                     Values
  ----------                     ------
  User-Name                      alice
  Class                          CACS:…:ise/…                                              ► attribut Class d'ISE (corrélation des sessions)
```

► Mauvais mot de passe : `Result Code: Authentication failed` et, dans ISE **Operations > RADIUS > Live Logs**, une ligne rouge « 22040 Wrong password or invalid shared secret ». Secret erroné : `No response received from server` (ISE jette silencieusement) et Live Logs « 11036 The Message-Authenticator RADIUS attribute is invalid » ou rien du tout si le WLC n'est pas un NAD connu.

## 5. `show wlan 2` — WLC1 (Lab 2.1)

```
Security
   Wi-Fi Protected Access (WPA/WPA2)............. Enabled
      WPA2 (RSN IE)............................... Enabled
         AES Cipher Suite......................... Enabled
      Auth Key Management
         802.1x................................... Disabled
         PSK...................................... Enabled                                 ► WPA2-Personal, clé ASCII NetCorpDevices24 (jamais affichée)
         CCKM..................................... Disabled
         FT-1X(802.11r)........................... Disabled
```

## 6. `show wlan 3` et `show netuser summary` — WLC2 (Lab 2.2)

```
Security
   802.11 Authentication:........................ Open System
   Wi-Fi Protected Access (WPA/WPA2)............. Disabled                                 ► couche 2 ouverte
   Web Based Authentication...................... Enabled                                  ► couche 3 : portail
      Web Authentication Type.................... Internal (Default)                         ► page servie par le WLC sur la virtual IP (192.0.2.1)
   Pre-authentication ACL....................... none                                      ► seul DNS/DHCP passent avant login (automatique)
Mobility Anchor List
 WLAN ID     IP Address            Status
 3           172.16.99.22          Up
```

```
(WLC2) >show netuser summary
Maximum logins allowed for a given username ........ Unlimited
User Name    WLAN Id    User Type    Lifetime    Description
---------    -------    ---------    --------    -----------
guest1       3          Guest        86400       Invite-salon                              ► 24 h, puis le compte disparaît ; défini sur l'ANCRE
```

## 7. `show client detail` — états à reconnaître

```
Policy Manager State............................. RUN                                      ► client opérationnel
Policy Manager State............................. 8021X_REQD                               ► bloqué dans l'EAP : RADIUS, certificat, identifiants
Policy Manager State............................. DHCP_REQD                                ► authentifié, pas d'adresse : relais/pool/VLAN
Policy Manager State............................. WEBAUTH_REQD                             ► associé, en attente du portail (invité pas encore connecté)
Policy Type...................................... WPA2
Encryption Cipher................................ CCMP (AES)
EAP Type......................................... PEAP                                      ► méthode négociée par le supplicant
```

## 8. Côté ISE — Live Logs (lecture)

| Colonne | Succès alice | Échec typique |
|---|---|---|
| Status | ✅ | ❌ |
| Identity | alice | alice / INVALID |
| Endpoint ID | MAC du client | — |
| Authentication Policy | Default >> Default | Default >> Default |
| Authorization Policy | Default >> Basic_Authenticated_Access | — |
| Authorization Profiles | PermitAccess | — |
| Failure Reason | — | 22040 Wrong password… / 11001 Received RADIUS Access-Request de NAD inconnu… / 12321 PEAP failed SSL/TLS handshake because the client rejected the ISE local-certificate |

► 12321 est l'erreur « le client ne fait pas confiance au certificat serveur » : rien à voir avec le mot de passe (PEAP, question Q08).
