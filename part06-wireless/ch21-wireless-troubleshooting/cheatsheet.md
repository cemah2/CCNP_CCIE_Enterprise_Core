# Cheatsheet — Chapitre 21 : Troubleshooting Wireless Connectivity

## Méthode

1. **RF / association** : à portée ? WLAN et radio activés ? signal ≥ −67 dBm, SNR ≥ 20-25 dB ?
2. **Authentification** : clé PSK, RADIUS (activé, joignable, secret, politique), WebAuth (ancre).
3. **Adresse IP** : interface / VLAN, trunk, serveur DHCP indiqué, plages libres.

États AireOS : START → 8021X_REQD → L2AUTHCOMPLETE → DHCP_REQD → WEBAUTH_REQD → **RUN**.

## 9800 ↔ AireOS

| 9800 | AireOS |
|---|---|
| Client 360 | `show client detail <mac>` |
| Radioactive Trace | `debug client <mac>` · `debug disable-all` |
| AP statistics / Join Statistics | `show ap summary` · `show ap join stats summary all` · `show ap join stats detailed <mac>` |
| Radios (canal, puissance, utilisation) | `show advanced 802.11a summary` · `show ap auto-rf 802.11a <ap>` |
| Tags de l'AP | `show ap config general <ap>` · `show wlan apgroups` |
| Journaux | `show msglog` · `show traplog` |

## Bilan de santé

```
show sysinfo · show interface summary · show interface detailed <nom>
show wlan summary · show mobility summary · show mobility anchor
show radius summary · show 802.11a · show 802.11b
test aaa radius username <u> password <p> wlan-id <id> · test aaa show radius
R1 : show ip dhcp pool · show ip dhcp binding · show hosts
SW1 : show interfaces trunk
```

## Causes fréquentes

Signal faible / SNR bas (couverture, interférences) · co-canal en 2,4 GHz · WLAN ou radio désactivé · VLAN manquant sur un trunk · mauvaise passerelle ou mauvais serveur DHCP sur une interface · pool DHCP vide · RADIUS désactivé, filtré ou secret faux · sécurité différente entre ancre et foreign · AP : DTLS (horloge, certificats), heartbeats perdus.
