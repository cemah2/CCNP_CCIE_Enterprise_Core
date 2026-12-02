# Fiche de commandes — Chapitre 5 : VTP, DTP, EtherChannel

## VTP

| Tâche | Commande |
|---|---|
| Version / domaine / rôle / mot de passe | `vtp version {1\|2\|3}` · `vtp domain NOM` · `vtp mode {server\|client\|transparent\|off}` · `vtp password MDP` |
| Serveur primaire (v3, exec) | `vtp primary [vlan\|mst] [force]` |
| Vérifier | `show vtp status` (version, domaine, mode, révision, primaire, digest) · `show vtp password` · `show vtp counters` |
| Remettre la révision à 0 | changer le domaine, ou passer en transparent puis revenir |

## DTP

| Tâche | Commande |
|---|---|
| Modes | `switchport mode {trunk \| dynamic desirable \| dynamic auto \| access}` |
| Couper DTP | `switchport nonegotiate` (avec `trunk` ou `access`) |
| Vérifier | `show interfaces X switchport` (*Administrative/Operational Mode*, *Negotiation of Trunking*) · `show dtp interface X` · `show interfaces trunk` (colonne *Mode* : on/auto/desirable) |

## EtherChannel

| Tâche | Commande |
|---|---|
| Statique | `channel-group N mode on` |
| LACP | `channel-group N mode {active \| passive}` |
| PAgP | `channel-group N mode {desirable \| auto} [non-silent]` |
| L3 | `no switchport` sur les membres **avant** `channel-group`, puis `interface port-channel N` → `no switchport` → `ip address …` |
| LACP fast (membres) | `lacp rate fast` |
| Minimum de membres | `port-channel min-links N` (sur le Po) |
| Maximum de membres | `lacp max-bundle N` (sur le Po) |
| Priorité système / de port | `lacp system-priority P` (global) · `lacp port-priority P` (membre) |
| Hachage | `port-channel load-balance {src-dst-ip \| src-dst-mixed-ip-port \| src-mac \| …}` |

## Vérification EtherChannel

| Commande | Pour voir… |
|---|---|
| `show etherchannel summary` | état du Po (`SU`, `RU`, `SD`, `SM`) et des membres (`P`, `H`, `s`, `I`, `D`) |
| `show interfaces port-channel N` | bande passante agrégée, membres |
| `show etherchannel port` | détail par membre : mode, partenaire, *Load* |
| `show lacp neighbor [detail]` · `show lacp sys-id` · `show lacp internal` · `show lacp counters` | LACP |
| `show pagp neighbor` · `show pagp counters` | PAgP |
| `show etherchannel load-balance` | méthode de hachage par type de trafic |

## Repères

| Élément | Valeur |
|---|---|
| MAC LACP | `01:80:C2:00:00:02` (Slow Protocols, 0x8809) |
| MAC PAgP / VTP / DTP | `01:00:0C:CC:CC:CC` (SNAP 0x0104 / 0x2003 / 0x2004) |
| LACP lent / rapide | 30 s (panne détectée en 90 s) / 1 s (en 3 s) |
| VTP summary | toutes les 300 s |
| DTP | toutes les 30 s ; exige le même domaine VTP |
| Plages VTP | v1/v2 : VLAN 1-1005 · v3 : 1-4094 |

## Pièges

- La configuration se fait sur l'interface **Port-channel**, pas sur un membre isolé.
- `passive`/`passive` ou `auto`/`auto` = pas de bundle.
- `on` ne détecte pas une panne « invisible » (équipement intermédiaire).
- `min-links` > `max-bundle` = Po toujours down.
- Le statut de serveur primaire VTP v3 n'est **pas** dans la running-config.
