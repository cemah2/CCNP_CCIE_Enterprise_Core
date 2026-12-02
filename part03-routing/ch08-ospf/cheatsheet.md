# Cheatsheet — Chapitre 8 : OSPF

## Repères

| Élément | Valeur |
|---|---|
| Protocole IP | 89 |
| Multicast | 224.0.0.5 (tous les routeurs OSPF) · 224.0.0.6 (DR/BDR) |
| AD | 110 (interne et externe) |
| Métrique | coût = référence / bande passante (référence par défaut 100 Mb/s) |
| Paquets | 1 Hello · 2 DBD · 3 LSR · 4 LSU · 5 LSAck |
| États | Down → Init → 2-Way → ExStart → Exchange → Loading → Full |
| Router-id | `router-id` > plus haute loopback active > plus haute interface active |
| Timers par défaut | broadcast et p2p : Hello 10 s / Dead 40 s |

## Configuration

```
router ospf 1
 router-id 10.255.255.1
 auto-cost reference-bandwidth 100000          ! même valeur PARTOUT
 passive-interface default
 no passive-interface Ethernet0/0
 network 10.100.0.0 0.0.0.255 area 0           ! méthode network
 default-information originate [always]         ! annonce 0/0 (O*E2)
!
interface Ethernet0/1
 ip ospf 1 area 0                               ! méthode interface (prioritaire)
 ip ospf priority 0                             ! 0 = jamais DR/BDR
 ip ospf cost 5000
 ip ospf hello-interval 2                       ! Dead = 4 × Hello si non fixé
 ip ospf dead-interval 8
 ip ospf network point-to-point                 ! pas de DR, voisin unique
!
interface Loopback1
 ip ospf network point-to-point                 ! annonce le vrai masque au lieu du /32
```

`clear ip ospf process` : applique un nouveau router-id et relance l'élection du DR (non préemptive).

## Vérification

| Commande | Pour voir |
|---|---|
| `show ip ospf interface brief` | zone, coût, état (DR/BDR/DROTH/P2P/LOOP), voisins |
| `show ip ospf interface e0/0` | type, priorité, DR/BDR, timers, passive |
| `show ip ospf neighbor` | RID, priorité, état/rôle, dead time |
| `show ip ospf` | router-id, référence de bande passante, zones |
| `show ip protocols` | réseaux, passives, sources d'information |
| `show ip route ospf` | routes `O`, `O*E2` |
| `show ip ospf database` | LSDB (aperçu, chapitre 9) |
| `debug ip ospf adj` · `debug ip ospf hello` | formation de l'adjacence, désaccords |

## Conditions d'adjacence

RID uniques · même sous-réseau et masque (sauf p2p) · même MTU · même zone · même activation du DR (type de réseau) · mêmes Hello/Dead · même authentification · mêmes indicateurs de type de zone.

| Symptôme | Cause probable |
|---|---|
| Aucun voisin, logs « mismatched » | zone, masque, Hello/Dead, authentification |
| Bloqué en EXSTART/EXCHANGE | MTU différente |
| Deux voisins en 2WAY | normal entre DROTHER |
| `DUP_RTRID` | router-id dupliqué |
| Réseau annoncé mais aucun voisin sur l'interface | interface passive |
| `O*E2` absente | pas de route par défaut sur l'annonceur (sans `always`) |
