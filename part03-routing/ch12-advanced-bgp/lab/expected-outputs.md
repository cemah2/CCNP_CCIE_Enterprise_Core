# Chapitre 12 — Sorties de référence annotées

État : `lab/solutions/` (NetCorp double-raccordé, pas de transit, `ISP1-IN` avec local preference, prepend vers le FAI 2, NO_EXPORT sur SERVERS, communautés du FAI 1).

---

## 1. `show bgp ipv4 unicast` — R2 (avant `next-hop-self`, Lab 1.1)

```
     Network          Next Hop            Metric LocPrf Weight Path
 * i 192.0.2.0        10.1.3.3                 0    100      0 64501 i           ► * sans > : valide mais PAS best ; next-hop 10.1.3.3 = adresse du FAI 1, inconnue de R2
 *>  100.64.4.0/24    10.2.4.4                 0             0 64502 i
```

► Un next-hop iBGP n'est pas réécrit : R2 doit savoir joindre 10.1.3.3, ce qu'aucun IGP ne lui dit ici. Après `neighbor 10.1.2.2 next-hop-self` sur R1 : `*>i 192.0.2.0  10.1.2.1`. `show bgp ipv4 unicast 192.0.2.0/24` donnait avant la correction : `10.1.3.3 (inaccessible) from 10.1.2.1`.

## 2. `show bgp ipv4 unicast neighbors 10.1.3.1 routes` — R3 (ce que NetCorp envoie au FAI 1, avant le filtre)

```
     Network          Next Hop            Metric LocPrf Weight Path
 *>  100.64.4.0/24    10.1.3.1                               0 65001 64502 i      ► NetCorp ré-annonce le réseau du FAI 2 : TRANSIT involontaire
 *>  172.16.10.0/24   10.1.3.1                 0             0 65001 i
 *>  172.16.30.0/24   10.1.3.1                 0             0 65001 i
 *   198.51.100.0     10.1.3.1                               0 65001 64502 64503 i ► et même Internet via le FAI 2
```

► Après `filter-list 1 out` (`ip as-path access-list 1 permit ^$`) : seuls les préfixes à AS_PATH vide **au départ** (locaux à 65001) sortent. `^65001$` ne marcherait pas : le filtre s'applique **avant** l'ajout de l'AS local.

## 3. `show bgp ipv4 unicast regexp _64502$` — R1 (Lab 1.2)

```
     Network          Next Hop            Metric LocPrf Weight Path
 *>i 100.64.4.0/24    10.1.2.2                 0    100      0 64502 i           ► se termine par 64502 : originé par le FAI 2
```

Rappels : `^$` = local ; `^64501_` = reçu directement du FAI 1 ; `_64503_` = a traversé Internet ; `^64501_64503_` = reçu du FAI 1 **et** venu d'Internet juste derrière.

## 4. `show ip prefix-list` et `show bgp ipv4 unicast neighbors 10.1.3.3 advertised-routes` — R1

```
ip prefix-list PL-NETCORP-ISP1: 2 entries
   seq 5 permit 172.16.0.0/16                                                     ► correspondance EXACTE (pas de le/ge)
   seq 10 permit 172.16.10.0/24
```

```
     Network          Next Hop            Metric LocPrf Weight Path
 *>  172.16.0.0       0.0.0.0                            32768 i                   ► l'agrégat (sans summary-only : les composants restent annoncés… s'ils passent le filtre)
 *>  172.16.10.0/24   0.0.0.0                  0         32768 i
 *>  172.16.30.0/24   0.0.0.0                  0         32768 i                   ► annoncé, mais avec NO_EXPORT (sortie 8)
```

► Lab 1.3, étape 3 : prefix-list et filter-list cohabitent dans le même sens (ET logique) ; prefix-list et **distribute-list** s'excluent (`% Prefix-list and distribute-list cannot co-exist`).

## 5. `show bgp ipv4 unicast 198.51.100.0/24` — R2 (après le Lab 2.1 : local preference)

```
BGP routing table entry for 198.51.100.0/24, version 22
Paths: (2 available, best #2, table default)
  Advertised to update-groups:
     1
  Refresh Epoch 1
  64502 64503
    10.2.4.4 from 10.2.4.4 (10.255.255.4)
      Origin IGP, localpref 100, valid, external                                   ► eBGP, mais localpref 100
      rx pathid: 0, tx pathid: 0
  Refresh Epoch 1
  64501 64503
    10.1.2.1 from 10.1.2.1 (10.255.255.1)
      Origin IGP, metric 0, localpref 200, valid, internal, best                   ► iBGP avec localpref 200 : GAGNE — la local preference (étape 2) passe avant eBGP > iBGP (étape 7)
      rx pathid: 0, tx pathid: 0x0
```

► La local preference est **transmise en iBGP** (R1 l'a posée en entrée, R2 la voit) et jamais en eBGP. `show bgp ipv4 unicast 198.51.100.0/24 best-path-reason` sur R2 : `Local Pref`.

## 6. `show bgp ipv4 unicast 192.0.2.0/24` — R1 avec `ip bgp-community new-format` (Lab 2.2)

```
  64501
    10.1.3.3 from 10.1.3.3 (10.255.255.3)
      Origin IGP, metric 0, localpref 300, valid, external, best                   ► 300 : séquence 10 de ISP1-IN (réseaux propres au FAI 1)
      Community: 64501:100                                                          ► ancien format : 4227924068 (64501 × 65536 + 100)
```

## 7. `show route-map ISP1-IN` — R1

```
route-map ISP1-IN, permit, sequence 10
  Match clauses:
    community (community-list filter): CL-ISP1-OWN
  Set clauses:
    local-preference 300
  Policy routing matches: 0 packets, 0 bytes                                        ► compteurs de PBR, sans objet pour BGP
route-map ISP1-IN, permit, sequence 20
  Match clauses:
    as-path (as-path filter): 2                                                     ► _64502$ : routes du FAI 2 vues par le FAI 1
  Set clauses:
    local-preference 50
route-map ISP1-IN, permit, sequence 30
  Match clauses:                                                                    ► aucune : tout le reste
  Set clauses:
    local-preference 200
```

► Sans la séquence 30 (ou un `permit` final sans match), tout ce qui ne correspond pas aux séquences 10 et 20 serait **refusé** (deny implicite) : ticket T4. Deux `match` sur deux lignes = **ET** ; plusieurs valeurs sur une même ligne `match ip address prefix-list A B` = **OU**.

## 8. `show bgp ipv4 unicast 172.16.30.0/24` — R3 (NO_EXPORT reçu, Lab 2.5)

```
  65001
    10.1.3.1 from 10.1.3.1 (10.255.255.1)
      Origin IGP, metric 0, localpref 100, valid, external, best
      Community: no-export                                                          ► bien connue : R3 l'installe, l'annonce en iBGP, mais JAMAIS en eBGP
```

Sur R5 : `% Network not in table`. Sans `neighbor 10.1.3.3 send-community` sur R1, R3 aurait reçu le préfixe **sans** communauté et l'aurait propagé à Internet.

## 9. `show bgp ipv4 unicast 172.16.0.0/16` — R5 (prepend, Lab 2.4)

```
Paths: (2 available, best #1, table default)
  64501 65001
    10.3.5.3 from 10.3.5.3 (10.255.255.3)
      Origin IGP, localpref 100, valid, external, best                              ► 2 AS
  64502 65001 65001 65001
    10.4.5.4 from 10.4.5.4 (10.255.255.4)
      Origin IGP, localpref 100, valid, external                                    ► 4 AS : perd à l'étape « AS_PATH le plus court »
```

`show bgp ipv4 unicast 172.16.0.0/16 best-path-reason` → `AS Path`. Pour 172.16.20.0/24, R5 n'a qu'**un** chemin (via le FAI 2) : le plus long préfixe (étape 0 de la RIB) l'emporte sur toute politique BGP.

## 10. `show bgp ipv4 unicast 198.51.100.0/24 best-path-reason` — R2 avec `weight 500` (Lab 2.3)

```
BGP routing table entry for 198.51.100.0/24, version 31
Paths: (2 available, best #1, table default)
  64502 64503
    10.2.4.4 from 10.2.4.4 (10.255.255.4)
      Origin IGP, localpref 100, weight 500, valid, external, best                  ► weight 500 > 0 : étape 1, avant la local preference
      Best path reason: Weight
  64501 64503
    10.1.2.1 from 10.1.2.1 (10.255.255.1)
      Origin IGP, metric 0, localpref 200, valid, internal
```

► Le weight est **local au routeur** : R1 n'est pas affecté. Ordre à connaître par cœur : Weight → Local Pref → locally originated → AIGP → AS_PATH → Origin → MED → eBGP > iBGP → métrique IGP → plus ancien → RID → cluster list → adresse de voisin.

## 11. Lab 2.7 — MED vue de R5

```
     Network          Next Hop            Metric LocPrf Weight Path
 *>  172.16.0.0       10.3.5.3                10             0 64501 65001 i          ► MED 10 (colonne Metric)
 *                    10.4.5.4               500             0 64502 65001 i          ► MED 500 : visible mais NON comparée (AS voisins différents)…
```

… jusqu'à `bgp always-compare-med` sur R5, où `best-path-reason` devient `MED`. Sans MED envoyée, la valeur par défaut est 0 (la meilleure) ; `bgp bestpath med missing-as-worst` inverse ce choix.
