# Cheatsheet — Chapitre 11 : BGP

## Repères

| Élément | Valeur |
|---|---|
| Transport | TCP 179 (multi-hop possible, route vers le voisin requise ; une route par défaut ne suffit pas) |
| ASN privés | 64512-65534 · 4 200 000 000-4 294 967 294 |
| AD | eBGP 20 · iBGP 200 · agrégat local 200 |
| Messages | OPEN · UPDATE · NOTIFICATION · KEEPALIVE |
| Timers Cisco | hold 180 s, keepalive 60 s (1/3 du hold négocié = le plus petit des deux) |
| États | Idle → Connect → Active → OpenSent → OpenConfirm → Established |
| Tables | Adj-RIB-In · Loc-RIB · Adj-RIB-Out |
| AFI/SAFI | IPv4 unicast 1/1 · IPv6 unicast 2/1 |

## eBGP / iBGP

| | eBGP | iBGP |
|---|---|---|
| TTL | 1 | 255 |
| NEXT_HOP | réécrit | conservé |
| AS_PATH | prepend | inchangé |
| Ré-annonce iBGP → iBGP | — | interdite → maillage complet |

## Configuration

```
router bgp 65001
 bgp router-id 10.255.255.1
 bgp log-neighbor-changes
 no bgp default ipv4-unicast
 neighbor 10.1.2.2 remote-as 64501
 neighbor 2001:DB8:1:2::2 remote-as 64501
 !
 address-family ipv4
  network 172.16.10.0 mask 255.255.255.0                  ! préfixe EXACT dans la RIB
  aggregate-address 172.16.0.0 255.255.0.0 summary-only [as-set]
  redistribute connected                                   ! origine « ? »
  neighbor 10.1.2.2 activate
 exit-address-family
 !
 address-family ipv6
  network 2001:DB8:16:10::/64
  aggregate-address 2001:DB8:16::/48 summary-only
  neighbor 2001:DB8:1:2::2 activate
 exit-address-family
```

Agrégation « statique » : `ip route 172.16.0.0 255.255.0.0 Null0` + `network 172.16.0.0 mask 255.255.0.0`.

## Vérification

| Commande | Pour voir |
|---|---|
| `show bgp ipv4 unicast summary` | sessions, état, préfixes reçus |
| `show bgp ipv4 unicast neighbors <ip>` | timers, capacités, compteurs, raison du dernier reset |
| `show bgp ipv4 unicast` | Loc-RIB : `*` valide, `>` meilleur, `i` iBGP, `s` supprimé |
| `show bgp ipv4 unicast <préfixe/len>` | tous les chemins et attributs |
| `show bgp ipv4 unicast neighbors <ip> advertised-routes` | Adj-RIB-Out |
| `show ip route bgp` · `show ipv6 route bgp` | RIB |
| `show tcp brief` | qui a initié la session (port source aléatoire) |
| `clear bgp ipv4 unicast <ip> [soft]` | réinitialisation |

## Dépannage express

| Symptôme | Cause probable |
|---|---|
| Active | TCP n'aboutit pas : adresse, route, mot de passe, source |
| Idle + NOTIFICATION | AS, RID, version incorrects |
| Préfixe absent de la Loc-RIB | `network` sans préfixe exact dans la RIB |
| Préfixe sans `>` | next-hop injoignable |
| Trou noir dans l'AS de transit | maillage iBGP incomplet |
| Agrégat rejeté par un AS | `as-set` contenant cet AS |
