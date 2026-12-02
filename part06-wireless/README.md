# Partie VI — Wireless (📘 hors blueprint v1.2)

| Chapitre | Thèmes | Pratique | Statut |
|---|---|---|---|
| [17. Wireless Signals and Modulation](ch17-wireless-signals/README.md) | bandes et canaux, dB, dBm, EIRP, bilan de liaison, FSPL, RSSI, SNR, modulations, 802.11, MIMO | calculs + [`rf.py`](ch17-wireless-signals/rf.py) | ✅ |
| [18. Wireless Infrastructure](ch18-wireless-infrastructure/README.md) | modèles de déploiement, CAPWAP, découverte et choix du WLC, modes d'AP, profils et tags, antennes | lab vWLC | ✅ |
| [19. Roaming and Location Services](ch19-roaming-location/README.md) | itinérance L2/L3, ancre et foreign, CCKM, 802.11r, groupes de mobilité, localisation | lab vWLC | ✅ |
| [20. Authenticating Wireless Clients](ch20-wireless-auth/README.md) | ouvert, PSK, WPA3/SAE, 802.1X/EAP, RADIUS, WebAuth | lab vWLC + ISE | ✅ |
| [21. Troubleshooting Wireless Connectivity](ch21-wireless-troubleshooting/README.md) | méthode client, Client 360, traces, join des AP, radios | lab vWLC (+ ISE) | ✅ |

**Le domaine Wireless a été retiré du blueprint ENCOR v1.2**, mais il reste dans le livre et dans les réseaux d'entreprise.

## Le lab partagé `wireless-netcorp`

![Topologie du lab sans-fil](ch18-wireless-infrastructure/lab/topology.svg)

- Construit **une fois** depuis le chapitre 18 : `python3 scripts/lab.py build part06-wireless/ch18-wireless-infrastructure --start`.
- Premier démarrage des vWLC à la main (assistant, chapitre 18, Lab 1.1) ; les chapitres 19 à 21 partent de la solution du précédent (`lab.py push <chapitre> initial`).
- Les fichiers `WLC1.cfg` / `WLC2.cfg` sont des listes de commandes **AireOS** ; `{{mac:WLCx}}` est remplacé par la MAC de mobilité lue sur le contrôleur.
- ISE (16 Go) n'est nécessaire qu'à partir du chapitre 20.

## Limites assumées

| Ce que fait le livre | Ce que permet EVE-NG | Ce que fait le workbook |
|---|---|---|
| Catalyst 9800 (profils, tags) | vWLC AireOS 8.7 | mêmes fonctions en AireOS + tables de correspondance |
| AP qui rejoignent le WLC, clients | aucun AP virtuel | configuration de la découverte (DHCP, DNS), sorties d'exemple, exercices |
| WPA3 / SAE | absent d'AireOS 8.7 | papier uniquement |
| Client 802.1X | aucun client Wi-Fi | `test aaa radius` depuis le WLC + captures RADIUS |

> ⚠️ Le support des WLC dans `scripts/lab.py` (connexion, `push`, `break`, `check`) est **expérimental** : il a été écrit pour la CLI AireOS mais pas encore éprouvé sur ton vWLC. En cas de souci, applique les commandes à la main depuis `lab/solutions/WLCx.cfg` et signale l'erreur.

**Ce que cette partie apporte à NetCorp** : le Wi-Fi d'entreprise du siège, avec un contrôleur de secours, un SSID invités isolé dans un VLAN dédié et des employés authentifiés par ISE.

**Contenu v2 (chaque chapitre)** : `quiz.yaml` (20 QCM format examen : `python3 scripts/quiz.py --chapitre N`) et `lab/expected-outputs.md` (sorties WLC/ISE annotées, ou résultats `rf.py` pour le ch. 17). Pas de lab chronométré en sans-fil : les items wireless de l'examen sont surtout conceptuels et les vWLC n'ont pas d'AP ; les tickets du chapitre 21 jouent ce rôle.
