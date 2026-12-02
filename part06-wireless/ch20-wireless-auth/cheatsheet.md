# Cheatsheet — Chapitre 20 : Authenticating Wireless Clients

## Méthodes

| Méthode | Authentifie | Chiffre |
|---|---|---|
| Ouverte | — | — (invités, + WebAuth) |
| WPA / WPA2 / WPA3 Personnel | clé partagée (PSK ; SAE en WPA3) | TKIP / AES-CCMP / AES-CCMP-GCMP |
| WPA / WPA2 / WPA3 Entreprise | 802.1X + RADIUS | clés par client |
| WebAuth | page web (WLC ou ISE) | selon la couche 2 |

SAE (WPA3-Personnel) : pas d'attaque par dictionnaire hors ligne, *forward secrecy*. Un WLAN vaut sa suite la plus faible : éviter WPA/TKIP et les modes mixtes. WPA3 : AireOS ≥ 8.10 (pas sur le vWLC 8.7).

## 802.1X

Supplicant (client) ↔ EAPOL ↔ Authenticator (AP + WLC) ↔ RADIUS ↔ Serveur (ISE).
Méthodes EAP (LEAP, EAP-FAST, PEAP, EAP-TLS, EAP-TTLS, EAP-SIM) : configurées sur le serveur et le client, **pas sur le WLC**.
Clés : PMK → PTK (unicast) · GMK → GTK (broadcast). 4-way handshake : ANonce · SNonce + MIC · GTK + MIC · MIC.

## WebAuth

LWA : base interne · base externe (RADIUS / LDAP) · redirection externe · passthrough (charte). CWA : portail et comptes sur ISE. Avec une ancre : WebAuth sur l'ancre, sécurité identique sur ancre et foreign.

## AireOS 8.7

```
config radius auth add 1 172.16.30.10 1812 ascii <secret>
config radius acct add 1 172.16.30.10 1813 ascii <secret>
config radius auth enable 1 / disable 1
config wlan radius_server auth add <wlan> <index>
config wlan security wpa akm 802.1x enable|disable <wlan>
config wlan security wpa akm psk enable <wlan>
config wlan security wpa akm psk set-key ascii <clé> <wlan>
config wlan security web-auth enable <wlan>
config wlan security web-passthrough enable <wlan>
config netuser add <user> <mdp> wlan <wlan> userType guest lifetime <s> description <txt>
show radius summary · show wlan <id> · show netuser summary
test aaa radius username <u> password <p> wlan-id <id>  ·  test aaa show radius
```

## 9800 (livre) ↔ AireOS

AAA Servers/Groups ↔ `config radius auth add` · AAA Method List (dot1x) ↔ `config wlan radius_server` · WebAuth parameter map ↔ `web-auth` + `config custom-web` · Policy profile ↔ interface du WLAN.
