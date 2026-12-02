# Cheatsheet — Chapitre 19 : Roaming and Location Services

## Itinérance

| Cas | Mécanisme |
|---|---|
| AP autonomes | réassociation ; chaque AP tient sa table ; les switchs réapprennent la MAC |
| Intracontrôleur | le WLC change le tunnel CAPWAP du client |
| Intercontrôleur niveau 2 | même VLAN des deux côtés : l'entrée du client passe au nouveau WLC |
| Intercontrôleur niveau 3 | VLAN différents : **ancre** (WLC d'origine) ↔ **foreign** (WLC actuel) via un tunnel entre WLC |
| Ancre statique | WLC choisi (DMZ invités) ; WLAN et sécurité identiques sur ancre et foreign |

Accélérateurs (même groupe de mobilité) : **CCKM** (contrôleur distribue les clés) · **key caching** (le client garde ses clés) · **802.11r** (clés négociées avant de quitter l'AP).

## Mobilité

- Groupe : jusqu'à **24** WLC, itinérance rapide. Liste : jusqu'à **72** entrées. Domaine = ce que contient la liste.
- Groupes différents mais dans la liste : itinérance possible, **authentification complète**.
- Absent de la liste : pas d'itinérance.
- AireOS 8.7 : contrôle UDP **16666**, données **EoIP** (IP 97) ; keepalive 10 s × 3.

```
show mobility summary
config mobility group member add <MAC> <IP> NETCORP
mping <IP pair>      ! contrôle
eping <IP pair>      ! données
config wlan mobility anchor add <wlan> <IP ancre>
show mobility anchor
config wlan security ft enable <wlan>
config wlan security wpa akm ft 802.1x enable <wlan>
```

## Localisation

RSS → distance (FSPL) · 1 AP = cercle · 3+ AP = trilatération · empreinte RF (calibration ou modèles) · *probe requests* entendues par plusieurs AP · WLC → Catalyst Center / Prime → Cisco Spaces, MSE, CMX (RTLS).
