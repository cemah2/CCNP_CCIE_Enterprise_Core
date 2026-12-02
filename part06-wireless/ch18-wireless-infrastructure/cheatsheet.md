# Cheatsheet — Chapitre 18 : Wireless Infrastructure

## Modèles et CAPWAP

Autonome · centralisé (WLC) · cloud (Meraki) · distribué / EWC (contrôleur intégré à un AP ou un switch) · FlexConnect (agence, commutation locale).
CAPWAP : contrôle **UDP 5246** (DTLS) · données **UDP 5247** (DTLS en option) · split-MAC (AP = temps réel, WLC = gestion).

## Vie d'un AP

Boot → Discovery → DTLS → Join → (image → reset) → Config → Run.
Découverte : primed / déjà connus · broadcast local (`ip helper-address` + `ip forward-protocol udp 5246`) · **DHCP option 43** · **DNS** `CISCO-CAPWAP-CONTROLLER.<domaine>`.
Choix : primed (primary > secondary > tertiary) → maître → moins chargé. Heartbeat 1-10 s. N+1 (WLC de secours) · SSO (paire active / standby).

## Option 43 (AP Cisco)

`f1` + longueur (4 × nb de WLC, en hexa) + adresses en hexa → 172.16.99.21 et .22 = `f108ac106315ac106316`.

## Modes d'AP

Local · FlexConnect · Monitor · Sniffer · Rogue detector · Bridge · Flex+Bridge · SE-Connect.

## 9800 ↔ AireOS

| 9800 | AireOS |
|---|---|
| WLAN profile | WLAN |
| Policy profile | interface dynamique + paramètres du WLAN |
| Policy tag | AP group (WLAN ↔ interface) |
| Site tag (AP join profile, Flex profile) | AP group, mode d'AP, groupe FlexConnect |
| RF tag (RF profiles) | RF profile du groupe |

## AireOS — commandes du lab

```
config interface create corp 50
config interface address dynamic-interface corp 172.16.50.21 255.255.255.0 172.16.50.254
config interface port corp 1
config interface dhcp dynamic-interface corp primary 172.16.50.254
config time ntp server 1 172.16.99.254
config wlan disable 1 / config wlan interface 1 corp / config wlan enable 1
config wlan create 2 NETCORP-DEVICES NETCORP-DEVICES
config advanced timers ap-heartbeat-timeout 10
config advanced backup-controller secondary WLC2 172.16.99.22
config wlan apgroup add AP-HQ
config wlan apgroup interface-mapping add AP-HQ 1 corp
config rf-profile create 802.11a RF-HQ-5G
config wlan apgroup profile-mapping add AP-HQ RF-HQ-5G
show sysinfo · show interface summary · show wlan summary · show wlan apgroups · show ap join stats summary all
```

## Antennes

Plans E (élévation) et H (azimut) · gain en dBi · ouverture = angle à −3 dB · même polarisation des deux côtés · omni (dipôle, 2-6 dBi) · directionnelles (patch, Yagi, parabole).
