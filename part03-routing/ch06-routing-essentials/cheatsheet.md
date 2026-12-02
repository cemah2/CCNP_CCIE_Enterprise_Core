# Fiche de commandes — Chapitre 6 : IP Routing Essentials

## Routes statiques

| Type | Commande |
|---|---|
| Récursive | `ip route R M NEXT-HOP [AD]` |
| Directement attachée (point-à-point) | `ip route R M INTERFACE [AD]` |
| Complète | `ip route R M INTERFACE NEXT-HOP [AD]` |
| Flottante | n'importe laquelle avec une AD supérieure à la route principale (`… 210`) |
| Null0 | `ip route R M Null0` |
| Suivie (IP SLA) | `ip route … track N` |
| Dans une VRF | `ip route vrf NOM R M NEXT-HOP` · fuite : `… NEXT-HOP global` |
| IPv6 | `ipv6 unicast-routing` · `ipv6 route P/L {NEXT-HOP \| INTERFACE [NEXT-HOP]} [AD]` — link-local ⇒ interface obligatoire |

## PBR

```
ip access-list extended ACL-VOICE
 permit ip 172.16.20.0 0.0.0.255 any
route-map PBR-VOICE permit 10
 match ip address ACL-VOICE
 set ip next-hop 10.2.3.3 10.2.4.4      ! le 1er next-hop joignable est utilisé
interface e0/0
 ip policy route-map PBR-VOICE          ! trafic ENTRANT
ip local policy route-map PBR-LOCAL     ! trafic généré par le routeur
```

## VRF

```
vrf definition MGMT
 address-family ipv4
 address-family ipv6
interface e0/2
 vrf forwarding MGMT        ! AVANT l'adresse IP (sinon elle est effacée)
 ip address 10.1.2.1 255.255.255.0
```

## Vérification

| Commande | Pour voir… |
|---|---|
| `show ip route [R [M] [longer-prefixes]]` | RIB, AD/métrique, *traffic share count* |
| `show ip route static` · `show ipv6 route static` | les statiques installées |
| `show ip cef R [detail]` · `show ip cef exact-route SRC DST` | la FIB, la récursion résolue, le chemin ECMP choisi |
| `show ip arp` | effet du proxy ARP (statique vers une interface Ethernet) |
| `show route-map` · `show ip policy` | correspondances PBR, interfaces concernées |
| `show vrf` · `show ip vrf interfaces` · `show ip route vrf NOM` · `ping vrf NOM …` | VRF |
| `traceroute D source S numeric` | le chemin réel (PBR, boucles) |

## AD par défaut

Connecté 0 · statique 1 · résumé EIGRP 5 · eBGP 20 · EIGRP 90 · OSPF 110 · IS-IS 115 · RIP 120 · EIGRP externe 170 · iBGP 200 · 255 = inutilisable.

## Pièges

- Plus long préfixe **avant** AD.
- Une statique récursive ne se résout pas par la route par défaut.
- Une statique ne détecte pas une panne côté voisin (sauf avec `track`).
- Le PBR est invisible dans la RIB et s'applique au trafic **entrant**.
- `vrf forwarding` efface l'adressage de l'interface.
