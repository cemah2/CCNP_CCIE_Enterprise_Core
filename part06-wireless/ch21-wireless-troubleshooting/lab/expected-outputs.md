# Chapitre 21 — Sorties de référence annotées

État : solution du chapitre 20. Ce chapitre est fait pour **lire** des sorties : voici le bilan de santé sain (Lab 1.1) et, pour chaque ticket, la ligne qui trahit la panne.

---

## 1. Bilan de santé sain — WLC1 (Lab 1.1)

```
(WLC1) >show interface summary
 corp             1    50       172.16.50.21    Dynamic No     No
 management       1    99       172.16.99.21    Static  Yes    No                      ► Ap Mgr Yes ; ping 172.16.99.254 OK

(WLC1) >show wlan summary
1        NETCORP-CORP / NETCORP-CORP            Enabled   corp                          ► les trois WLAN Enabled
2        NETCORP-DEVICES / NETCORP-DEVICES      Enabled   corp
3        NETCORP-GUEST / NETCORP-GUEST          Enabled   management

(WLC1) >show mobility summary
 00:50:56:a1:22:02  172.16.99.22     NETCORP      0.0.0.0       Up                      ► Up

(WLC1) >show radius summary
1    NM    172.16.30.10      1812    Enabled   2     2         Enabled  Disabled

(WLC1) >show 802.11a
802.11a Network.................................. Enabled                               ► T5 : Disabled
(WLC1) >show 802.11b
802.11b Network.................................. Enabled

(WLC1) >show client summary
Number of Clients................................ 0                                      ► normal sans AP réel
(WLC1) >show ap summary
Number of APs.................................... 0
(WLC1) >show msglog
*Dec 02 10:40:12.331: %MM-3-MEMBER_ADDED: mm_dir.c:… Member 172.16.99.22 added           ► rien d'anormal
```

```
R1# show ip dhcp pool WIFI-CORP
 Current index        IP address range                    Leased/Excluded/Total
 172.16.50.100        172.16.50.1      - 172.16.50.254     0     / 156     / 254         ► 254 − 156 = 98 adresses libres (.100-.199 moins 2)
SW1# show interfaces trunk
Port        Vlans allowed on trunk
Et0/0       30,40,50,99                                                                   ► vers R1
Et0/1       40,50,99                                                                      ► vers WLC1 : T1 retire le 99
Et0/2       40,50,99                                                                      ► vers WLC2
```

## 2. `debug client` et `debug aaa events` — Lab 1.2

```
(WLC1) >debug client 00:11:22:33:44:55
(WLC1) >show debug
MAC Addr 1.................................. 00:11:22:33:44:55                            ► le filtre : seuls les événements de cette MAC sortent
Debug Flags Enabled:
  dhcp packet enabled.
  dot11 mobile enabled.
  dot11 state enabled
  dot1x events enabled.
  dot1x states enabled.
  pem events enabled.
  pem state enabled.
(WLC1) >test aaa radius username alice password NetCorpAlice1 wlan-id 1
                                                                                          ► … rien dans le debug : le test n'est pas lié à cette MAC
(WLC1) >debug disable-all
(WLC1) >debug aaa events enable
(WLC1) >test aaa radius username alice password NetCorpAlice1 wlan-id 1
*aaaQueueReader: AuthenticationRequest: 0x7f…
*aaaQueueReader:   Callback.....................................0x…
*aaaQueueReader:   protocolType.................................0x00000001            ► RADIUS
*aaaQueueReader:   proxyState...................................00:11:22:33:44:55-00:00
*radiusTransportThread: 00:11:22:33:44:55 Successful transmission of Authentication Packet (pktId 7) to 172.16.30.10:1812 from server queue 0
*radiusTransportThread: 00:11:22:33:44:55 Access-Accept received from RADIUS server 172.16.30.10 (qid:0) with port:1812, pktId:7   ► réponse
*radiusTransportThread: 00:11:22:33:44:55 Processing Access-Accept for mobile 00:11:22:33:44:55
```

► Avec un vrai client, `debug client` est l'équivalent de la **Radioactive Trace** : on y lit, dans l'ordre, l'association (`Association received`), l'EAP (`dot1x - moving mobile … into Authenticating state`), les clés (`Key exchange done`), le PEM (`8021X_REQD → L2AUTHCOMPLETE → DHCP_REQD → RUN`) et le DHCP (`DHCP received op BOOTREQUEST`). La ligne où la séquence s'arrête est la panne.

## 3. Les tickets — la ligne décisive

| Ticket | Première commande utile | Ce qu'on y lit |
|---|---|---|
| **T1** AP de WLC1 perdus, mobilité Down | `SW1# show interfaces trunk` | `Et0/1  40,50` : le **99** manque ; sur R1 `ping 172.16.99.21` échoue |
| **T2** Invités sans adresse, pas de portail | `(WLC2) >show interface detailed guest` | `Primary DHCP Server ... 172.16.40.253` : serveur inexistant ; `show client detail` resterait en `DHCP_REQD` |
| **T3** Nouveaux clients CORP sans adresse | `R1# show ip dhcp pool WIFI-CORP` | `Leased/Excluded/Total … / 254 / 254` : plus rien de libre ; `show ip dhcp conflict` vide, `debug ip dhcp server events` : « no free address » |
| **T4** SSID CORP invisible sur WLC1 | `(WLC1) >show wlan summary` | `1  NETCORP-CORP … Disabled` |
| **T5** Plus de 5 GHz sur WLC1 | `(WLC1) >show 802.11a` | `802.11a Network.......... Disabled` ; `show 802.11b` : saturé de clients |
| **T6** WLC2 isolé hors VLAN 99 | `(WLC2) >show interface detailed management` | `IP Gateway........ 172.16.99.253` ; `ping 172.16.30.10` échoue, `ping 172.16.99.254` réussit |

## 4. Deux `show client detail` à comparer (clients réels)

```
Client sain                                        Client en échec 802.1X
Policy Manager State........ RUN                   Policy Manager State........ 8021X_REQD
Policy Type................. WPA2                  Policy Type................. WPA2
EAP Type.................... PEAP                  EAP Type.................... Unknown
IP Address.................. 172.16.50.117         IP Address.................. Unknown
Radio Signal Strength....... -52 dBm               Radio Signal Strength....... -54 dBm             ► RF identique : ce n'est pas la radio
Signal to Noise Ratio....... 38 dB                 Signal to Noise Ratio....... 36 dB
Client Statistics:
  Number of Data Retries.... 212                     (bloqué avant les données)
```

► Même RSSI/SNR → la première condition (RF) est remplie : le défaut est en 2 (authentification). Vérifier ensuite ISE Live Logs : identifiants ou certificat (12321).
