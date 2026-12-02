# Fiche de commandes — Chapitre 4 : MST

## Configuration

| Tâche | Commande |
|---|---|
| Entrer dans la région | `spanning-tree mst configuration` |
| Nom (sensible à la casse) | `name NETCORP` |
| Révision (doit être identique) | `revision 1` |
| Mapping | `instance 1 vlan 10,30` · `no instance 1 vlan 30` |
| Voir avant d'appliquer / annuler | `show pending` · `abort` (les changements s'appliquent en sortant du sous-mode) |
| Activer MST | `spanning-tree mode mst` |
| Priorité par instance | `spanning-tree mst N priority P` · `spanning-tree mst N root {primary \| secondary}` |
| Coût / priorité de port par instance | `spanning-tree mst N cost C` · `spanning-tree mst N port-priority P` (interface) |
| Temporisateurs (IST seulement) | `spanning-tree mst {hello-time \| forward-time \| max-age \| max-hops}` |

## Vérification

| Commande | Pour voir… |
|---|---|
| `show spanning-tree mst configuration [digest]` | nom, révision, mapping (et digest) |
| `show spanning-tree mst [N]` | arbre par instance, avec les VLAN mappés |
| `show spanning-tree mst interface X` | rôle du port dans chaque instance, Edge, Boundary, BPDU guard/filter |
| `show spanning-tree` | blocs `MST0`, `MST1`… (priorité = priorité + instance) |
| `show spanning-tree inconsistentports` | `PVST Sim. Inconsistent` |

## Repères

| Élément | Valeur |
|---|---|
| Instance 0 | IST : tous les ports, porte les BPDU de toutes les MSTI (M-records) |
| Instances disponibles | au moins 16 (0 à 15) |
| VLAN non mappé | va dans l'IST |
| Version de protocole du BPDU | 3 (MST) |
| Frontière | port vers un autre nom, une autre révision ou un autre mapping, ou vers un pont STP/RSTP/PVST+ |
| VLAN PVST+ associé à l'IST | VLAN 1 |

## Pièges

- Un nom avec une casse différente, ou une révision différente, crée deux régions.
- Le mapping n'est pas propagé : un seul switch différent sort de la région.
- Les VLAN de l'IST doivent passer sur **tous** les liens inter-switchs.
- Ne jamais élaguer un VLAN d'un lien utilisé par son instance.
- PVST+ meilleur que la région pour **certains** VLAN seulement = `*PVST_Inc`.
