# Cheatsheet — Chapitre 10 : OSPFv3

## Repères

| Élément | Valeur |
|---|---|
| Transport | IPv6, Next Header 89, source link-local |
| Multicast | FF02::5 (AllSPFRouters) · FF02::6 (AllDRouters) |
| Router-id | 32 bits, à configurer (0.0.0.0 sans IPv4 → pas d'adjacence) |
| Routes | `O` (intra) · `OI` (inter) · next-hop = link-local du voisin |
| Instance ID | IPv6 : 0 par défaut · IPv4 : 64-95 (RFC 5838) |
| Authentification | IPsec (en-têtes d'extension IPv6) |

## LSA

| LSA | Rôle |
|---|---|
| Router (1) · Network (2) | topologie seulement (utilisés par le SPF) |
| Inter-Area Prefix (ex-type 3) · Inter-Area Router (ex-type 4) | entre zones |
| Link (8) | link-local et préfixes du lien, portée = le lien |
| Intra-Area Prefix (9) | préfixes de la zone |

## Configuration

```
ipv6 unicast-routing
!
router ospfv3 1
 router-id 10.255.255.3
 passive-interface Ethernet0/1          ! niveau processus = les deux familles
 address-family ipv6 unicast
  area 1 range 2001:DB8:17::/48         ! résumé IPv6 (ABR)
 exit-address-family
 address-family ipv4 unicast
  area 1 range 172.17.0.0 255.255.0.0   ! résumé IPv4 (ABR)
 exit-address-family
!
interface Ethernet0/0
 ipv6 address FE80::3 link-local       ! IPv6 requis, même pour la famille IPv4
 ospfv3 1 ipv6 area 1
 ospfv3 1 ipv4 area 1
 ospfv3 network point-to-point
 ospfv3 hello-interval 10
```

Anciennes commandes : `ipv6 router ospf 1` / `ipv6 ospf 1 area 0`.

## Vérification

| OSPFv2 | OSPFv3 |
|---|---|
| `show ip ospf` | `show ospfv3` |
| `show ip ospf neighbor` | `show ospfv3 ipv6 neighbor` · `show ospfv3 ipv4 neighbor` |
| `show ip ospf interface [brief]` | `show ospfv3 interface [brief]` (une ligne par famille) |
| `show ip ospf database` | `show ospfv3 database` |
| `show ip route ospf` | `show ipv6 route ospf` · `show ip route ospfv3` |

## Pièges

- Résumé IPv6 : raisonner en **binaire sur l'hextet complet** (0x0010 = 0000 0000 0001 0000).
- Pas de `network` sous `router ospfv3`.
- Famille IPv4 : l'interface doit avoir IPv6 activé.
- Un désaccord (zone, timers…) peut ne toucher qu'une famille si on le configure par famille.
