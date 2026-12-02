# Fiche de commandes — Chapitre 2 : Spanning Tree Protocol

## Configuration (périmètre du chapitre 2)

| Tâche | Commande |
|---|---|
| Mode STP | `spanning-tree mode {pvst \| rapid-pvst \| mst}` |
| Méthode de coût | `spanning-tree pathcost method {short \| long}` — **identique partout** |
| Hello (1-10 s) | `spanning-tree vlan N hello-time S` |
| Forward Delay (4-30 s) | `spanning-tree vlan N forward-time S` |
| Max Age (6-40 s) | `spanning-tree vlan N max-age S` |

> Les temporisateurs **appliqués** sont ceux du **root**, transportés dans ses BPDU. Le placement du root, les coûts et priorités de port, PortFast et les gardes sont au chapitre 3.

## Vérification

| Commande | Pour voir… |
|---|---|
| `show spanning-tree summary` | mode, méthode de coût, nombre de ports par état et par VLAN |
| `show spanning-tree root` | root ID, coût, temporisateurs et root port, **par VLAN** |
| `show spanning-tree bridge` | Bridge ID local par VLAN |
| `show spanning-tree [vlan N]` | Root ID, Bridge ID, puis rôle, état, coût, prio.n° et type de chaque port |
| `show spanning-tree interface X [detail]` | VLAN présents sur le port, BPDU envoyés et reçus, transitions |
| `show spanning-tree [vlan N] detail` | nombre de TC, ancienneté du dernier et **port d'origine** (`from`) |
| `debug spanning-tree events` | transitions d'états, proposal/agreement (RSTP) |
| `show interfaces X \| include BW` | bande passante, d'où le coût STP par défaut |

## Lire une ligne de port

```
Interface  Role Sts Cost      Prio.Nbr Type
Et0/1      Altn BLK 100       128.2    P2p
```

| Champ | Valeurs |
|---|---|
| Role | `Root`, `Desg`, `Altn`, `Back` (`Mstr`, `Bound` en MST) |
| Sts | `FWD`, `BLK` (= discarding), `LIS`, `LRN`, `BKN` (cassé : incohérence) |
| Type | `P2p`, `Shr` (half duplex), `Edge`, `Peer(STP)` (voisin en 802.1D), `*PVID_Inc`, `*TYPE_Inc` … |

## Chiffres à connaître

| Élément | Valeur |
|---|---|
| Priorité par défaut | 32768 (+ n° de VLAN = sys-id-ext), par pas de 4096 |
| MAC de destination des BPDU | IEEE `01:80:C2:00:00:00` · PVST+/SSTP `01:00:0C:CC:CC:CD` |
| Temporisateurs | Hello 2 s · Max Age 20 s · Forward Delay 15 s |
| Coûts short / long | 10 Mb/s 100 / 2 000 000 · 100 Mb/s 19 / 200 000 · 1 Gb/s 4 / 20 000 · 10 Gb/s 2 / 2 000 |
| 802.1D | 30 s (listening + learning) · 50 s (Max Age + 30) |
| RSTP | voisin perdu après 3 × Hello = 6 s |

## Pièges classiques

- Un VLAN retiré d'un trunk change l'arbre **de ce VLAN seulement** (PVST+ : un arbre par VLAN).
- Des temporisateurs réglés sur un non-root n'ont aucun effet… jusqu'au jour où il devient root.
- Mélanger les méthodes de coût, ou les modes pvst et rapid-pvst, rend l'arbre ou la convergence imprévisibles.
- Sur IOL, `shutdown` d'un seul côté = panne **indirecte** (l'autre côté reste up).
