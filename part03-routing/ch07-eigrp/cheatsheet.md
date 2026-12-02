# Fiche de commandes — Chapitre 7 : EIGRP

> 📘 La configuration n'est plus dans le livre (2e édition), mais elle est indispensable pour pratiquer.

## Mode classique

```
router eigrp 100
 eigrp router-id 10.255.255.1
 passive-interface default
 no passive-interface Ethernet0/0
 network 10.0.0.0 [0.255.255.255]
 variance 2
 metric weights 0 1 0 1 0 0          ! TOS K1 K2 K3 K4 K5 (valeur par défaut)
interface Ethernet0/0
 delay 1                             ! dizaines de µs — LE bouton pour influencer EIGRP
 bandwidth 1000000                   ! kb/s — affecte aussi OSPF, QoS…
 ip hello-interval eigrp 100 5
 ip hold-time eigrp 100 15
 ip summary-address eigrp 100 172.17.0.0 255.255.0.0
```

## Mode nommé (wide metrics)

```
router eigrp NETCORP
 address-family ipv4 unicast autonomous-system 100
  af-interface default
   passive-interface
  af-interface Ethernet0/0
   no passive-interface
   hello-interval 5
   hold-time 15
   summary-address 172.17.0.0 255.255.0.0
  topology base
   variance 2
  network 10.0.0.0
  eigrp router-id 10.255.255.1
! conversion automatique d'une configuration classique :
router eigrp 100
 eigrp upgrade-cli NETCORP
```

## Vérification

| Commande | Pour voir… |
|---|---|
| `show ip eigrp neighbors [detail]` | voisins, Hold, SRTT/RTO, file Q, séquence |
| `show ip eigrp interfaces [detail]` | interfaces actives, Hello/Hold |
| `show ip protocols` · `show eigrp protocols` | AS, K-values, router-id, mode nommé (VR), rib-scale |
| `show ip eigrp topology [all-links \| préfixe]` | successeur, FD, RD, FS, états P/A |
| `show ip route eigrp` · `show ip route P` | `D`, `D EX`, *traffic share count* (variance) |
| `show ip eigrp traffic` | compteurs Hello/Update/Query/Reply |
| `debug eigrp fsm` · `debug eigrp packets query reply` | DUAL en direct |

## Chiffres à connaître

| Élément | Valeur |
|---|---|
| Protocole IP / multicast | 88 / 224.0.0.10 (MAC 01:00:5E:00:00:0A) |
| Paquets | Update 1 · Request 2 · Query 3 · Reply 4 · Hello 5 |
| AD | interne 90 · externe 170 · résumé 5 |
| Hello / Hold | 5 / 15 s ; 60 / 180 s si ≤ T1 |
| K-values par défaut | K1 = K3 = 1 ; K2 = K4 = K5 = 0 (K6 = 0 en wide) |
| Métrique classique | 256 × (10^7/BW_min[kb/s] + Σdélai[10 µs]) |
| Wide | échelle 65 536, délai en picosecondes |
| Métriques par défaut (table 7-4) | FastEthernet 28 160 · GigabitEthernet 2816 · 10 GE 512 · Ethernet 281 600 |

## Pièges

- La variance ne considère **que** les successeurs faisables.
- Des Hello différents n'empêchent pas l'adjacence, mais un hold-time inférieur au hello du voisin la fait flapper.
- AS ou K-values différents : pas d'adjacence.
- Le résumé crée une route Null0 (AD 5) sur le routeur qui résume.
