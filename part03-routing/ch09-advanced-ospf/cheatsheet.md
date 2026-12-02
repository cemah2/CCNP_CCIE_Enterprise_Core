# Cheatsheet — Chapitre 9 : Advanced OSPF

## Zones et rôles

| Terme | Définition |
|---|---|
| Zone 0 (backbone) | toutes les autres zones doivent s'y rattacher |
| ABR | interfaces en zone 0 **et** dans au moins une autre zone ; une LSDB et un SPF par zone |
| Routeur interne | toutes ses interfaces dans une seule zone |
| Area ID | 32 bits : `area 1` = `area 0.0.0.1` |
| `O` / `O IA` | intra-zone / inter-zones |

## LSA

| Type | Nom | Créateur | Portée |
|---|---|---|---|
| 1 | Router | chaque routeur | sa zone |
| 2 | Network | DR du segment | sa zone |
| 3 | Summary | ABR | autres zones |

- Séquence : la plus grande gagne. Âge : rafraîchi à 1800 s, purgé à 3600 s.
- Règles de l'ABR : type 1 → type 3 vers toutes les zones ; type 3 de la zone 0 → type 3 vers les zones non-backbone ; type 3 d'une zone non-backbone → **pas de relais** (d'où les réseaux discontigus).
- Métrique d'un type 3 régénéré = coût jusqu'à l'ABR d'origine + métrique reçue.

## Sélection de chemin

Intra-zone > inter-zones (via la zone 0) > externe. À coût égal : ECMP (4 chemins par défaut, `maximum-paths n`).

## Configuration

```
router ospf 1
 network 10.1.2.0 0.0.0.255 area 1
 network 10.2.3.0 0.0.0.255 area 0
 area 1 range 172.17.0.0 255.255.0.0 [cost 45]       ! résumé (sur TOUS les ABR de la zone)
 area 2 range 172.18.99.0 255.255.255.0 not-advertise ! filtrage par le résumé
 area 2 filter-list prefix PL-AREA2-IN in             ! type 3 entrant dans la zone 2
 maximum-paths 4
!
ip prefix-list PL-AREA2-IN seq 5 deny 172.17.0.0/16 le 32
ip prefix-list PL-AREA2-IN seq 10 permit 0.0.0.0/0 le 32
```

- Résumé : métrique = plus petit composant (sauf `cost`), route de rejet `Null0` sur l'ABR (AD 110).

## Vérification

| Commande | Pour voir |
|---|---|
| `show ip ospf` | « It is an area border router », zones |
| `show ip ospf interface brief` | zone de chaque interface |
| `show ip ospf database` | LSDB par zone |
| `show ip ospf database router [rid]` | LSA de type 1 |
| `show ip ospf database network` | LSA de type 2 |
| `show ip ospf database summary [préfixe]` | LSA de type 3 |
| `show ip ospf database self-originate` · `adv-router <rid>` | LSA d'un routeur |
| `show ip route ospf` | `O`, `O IA`, résumé vers Null0 |

## Dépannage express

| Symptôme | Cause probable |
|---|---|
| Un routeur à deux zones ne passe aucune route | il n'est pas en zone 0 (pas ABR) |
| LSA de type 3 dans la LSDB mais pas de route | reçu d'une zone non-backbone (discontinuité) |
| Le backbone voit encore les /24 | `area range` manquant sur un des ABR |
| Le trafic suit un mauvais ABR | `cost` du résumé, ou intra-zone préféré |
| Filtre sans effet | mauvais sens (`in`/`out`) ou mauvaise zone |
