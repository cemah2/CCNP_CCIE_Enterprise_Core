# Cheatsheet — Chapitre 12 : Advanced BGP

## Sélectionner des routes

```
! ACL étendue pour BGP : source = réseau, destination = masque
ip access-list extended ACL-ONLY-24
 permit ip 100.64.0.0 0.0.255.255 host 255.255.255.0
!
! Prefix-list : motif/longueur [ge n] [le n]   (longueur < ge <= le)
ip prefix-list PL-NETCORP-ISP1 seq 5 permit 172.16.0.0/16
ip prefix-list PL-ALL seq 5 permit 0.0.0.0/0 le 32
ipv6 prefix-list PL6 seq 5 permit 2001:db8::/32 le 128
!
! Regex d'AS_PATH
ip as-path access-list 1 permit ^$          ! routes locales
ip as-path access-list 2 permit _64502$     ! créées par l'AS 64502
!
! Communautés
ip bgp-community new-format
ip community-list standard CL-ISP1-OWN permit 64501:100
```

| Regex | Sens |
|---|---|
| `^$` | locale |
| `^200_` | reçue du voisin 200 |
| `_200$` | créée par 200 |
| `_200_` | a traversé 200 |
| `^200$` | reçue de 200 et créée par lui |

## Route-maps

```
route-map ISP1-IN permit 10
 match community CL-ISP1-OWN
 set local-preference 300
route-map ISP1-IN permit 20
 match as-path 2
 set local-preference 50
route-map ISP1-IN permit 30            ! sans match = tout ; sans elle = refus implicite
 set local-preference 200
```

- `match` sur plusieurs lignes = ET ; plusieurs valeurs sur une ligne = OU.
- `set` courants : `local-preference`, `weight`, `as-path prepend`, `metric` (MED), `origin`, `community … [additive]`, `ip next-hop`.
- `continue` : poursuivre vers une autre séquence après un `set`.
- Supprimer une séquence : `no route-map NOM permit 30` (sans numéro → toute la route-map !).

## Appliquer par voisin

```
router bgp 65001
 address-family ipv4
  neighbor 10.1.2.2 next-hop-self
  neighbor 10.1.3.3 send-community [standard|extended|both]
  neighbor 10.1.3.3 distribute-list ACL in|out      ! incompatible avec prefix-list (même sens)
  neighbor 10.1.3.3 prefix-list PL in|out
  neighbor 10.1.3.3 filter-list 1 in|out
  neighbor 10.1.3.3 route-map RM in|out
  neighbor 10.2.4.4 weight 500
!
clear bgp ipv4 unicast {ip|*} soft [in|out]           ! route refresh, sans coupure
```

## Communautés bien connues

| Nom | Effet |
|---|---|
| Internet | à annoncer sur Internet (filtrage manuel) |
| No_Advertise (0xFFFFFF02) | n'annoncer à personne |
| Local-AS (0xFFFFFF03) | pas hors de l'AS (confédérations) |
| No_Export (0xFFFFFF01) | pas aux voisins eBGP |

## Meilleur chemin

1 Weight ↑ · 2 Local pref ↑ · 3 origine locale · 4 AIGP ↓ · 5 AS_PATH ↓ · 6 Origine (i > e > ?) · 7 MED ↓ (même AS) · 8 eBGP > iBGP · 9 métrique IGP ↓ · 10 eBGP la plus ancienne · 11 RID ↓ · 12 cluster list ↓ · 13 adresse du voisin ↓

`show bgp ipv4 unicast <préfixe> best-path-reason` · `… bestpath`

| Objectif | Outil |
|---|---|
| Sortie d'un routeur | weight (entrant) |
| Sortie de l'AS | local preference (entrant) |
| Entrée déterministe | plus long préfixe |
| Entrée « suggérée » | prepend (sortant), MED (même AS) |
