# Fiche de commandes — Chapitre 3 : Advanced STP Tuning

## Topologie

| Tâche | Commande |
|---|---|
| Priorité explicite (0-61440, par pas de 4096) | `spanning-tree vlan N priority P` |
| Macro root (24576 / 28672 en général) | `spanning-tree vlan N root {primary \| secondary} [diameter D]` |
| Coût de port (tous VLAN / un VLAN) | `spanning-tree [vlan N] cost C` — sur le switch qui **reçoit** |
| Priorité de port (0-240, par pas de 16) | `spanning-tree [vlan N] port-priority P` — sur le switch **amont** |

## Protections

| Protection | Global | Interface | Effet |
|---|---|---|---|
| PortFast | `spanning-tree portfast [edge] default` | `spanning-tree portfast [edge]` · `… disable` · `… trunk` | Forwarding immédiat, pas de TCN |
| BPDU Guard | `spanning-tree portfast [edge] bpduguard default` | `spanning-tree bpduguard {enable \| disable}` | BPDU reçu → err-disabled |
| BPDU Filter | `spanning-tree portfast [edge] bpdufilter default` | `spanning-tree bpdufilter {enable \| disable}` | Global : quelques BPDU au démarrage. Interface : rien envoyé ni traité |
| Root Guard | — | `spanning-tree guard root` | BPDU supérieur → `*ROOT_Inc` |
| Loop Guard | `spanning-tree loopguard default` | `spanning-tree guard loop` | Plus de BPDU sur RP/Altn → `*LOOP_Inc` |
| UDLD | `udld {enable \| aggressive}` (fibre) | `udld port [aggressive]` · `udld port disable` | Lien unidirectionnel → log (normal) ou err-disabled (aggressive) |
| Error Recovery | `errdisable recovery cause {bpduguard \| udld \| …}` · `errdisable recovery interval 30-86400` | — | Réactivation automatique (300 s par défaut) |

## Vérification

| Commande | Pour voir… |
|---|---|
| `show spanning-tree summary` | défauts globaux (PortFast, BPDU Guard/Filter, Loop Guard) |
| `show spanning-tree vlan N` | type `Edge`, `*ROOT_Inc`, `*LOOP_Inc`, `BKN` |
| `show spanning-tree interface X detail` | « portfast mode », « Bpdu guard is enabled », « Root guard is enabled », BPDU envoyés/reçus |
| `show spanning-tree inconsistentports` | ports bloqués par une garde, par VLAN |
| `show interfaces status err-disabled` | ports err-disabled et leur cause |
| `show errdisable recovery` | causes avec récupération active, temps restant |
| `show udld neighbors` · `show udld X` | état bidirectionnel |

## Messages à reconnaître

| Message | Signification |
|---|---|
| `%SPANTREE-2-BLOCK_BPDUGUARD` + `%PM-4-ERR_DISABLE` | BPDU reçu sur un port protégé par BPDU Guard |
| `%SPANTREE-2-ROOTGUARD_BLOCK` / `ROOTGUARD_UNBLOCK` | BPDU supérieur rejeté / fin de l'incident |
| `%SPANTREE-2-LOOPGUARD_BLOCK` / `LOOPGUARD_UNBLOCK` | Perte de BPDU sur un RP/Altn / reprise |
| `%SW_MATM-4-MACFLAP_NOTIF` | Une même MAC alterne entre deux ports : boucle probable |
| `%PM-4-ERR_RECOVER` | Tentative de réactivation automatique |

## Pièges

- La macro `root primary` calcule une valeur **une fois**. Préfère fixer 0 et 4096.
- Root Guard sur un root port = isolement assuré.
- `bpdufilter enable` sur un trunk = boucle potentielle.
- Root Guard et Loop Guard sont exclusifs sur un même port (`spanning-tree guard` n'accepte qu'une valeur).
