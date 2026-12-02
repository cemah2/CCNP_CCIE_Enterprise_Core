# Cheatsheet — Chapitre 13 : Multicast

## Adresses

| Plage / adresse | Usage |
|---|---|
| 224.0.0.0/4 | tout le multicast (1110…) |
| 224.0.0.0/24 | contrôle local (TTL 1) : .1 hôtes · .2 routeurs · .5/.6 OSPF · .9 RIPv2 · .10 EIGRP · .13 PIM · .18 VRRP · .22 IGMPv3 · .102 HSRPv2/GLBP |
| 224.0.1.0/24 | .1 NTP · .39 Auto-RP announce · .40 Auto-RP discovery |
| 232.0.0.0/8 | SSM |
| 233.0.0.0/8 | GLOP : 233.<AS haut>.<AS bas>.0/24 |
| 239.0.0.0/8 | portée organisation |

MAC = `01:00:5E` + 0 + 23 bits de poids faible du groupe (32 groupes par MAC).

## IGMP

| | IGMPv2 | IGMPv3 |
|---|---|---|
| Rapport | 0x16, vers le groupe | 0x22, vers 224.0.0.22, avec sources (include/exclude) |
| Leave | 0x17 vers 224.0.0.2 | dans le rapport |
| Requête générale | 0x11 vers 224.0.0.1, Max Resp 10 s, toutes les 60 s | idem |
| Querier | plus petite IP ; reprise après 2 × intervalle | idem |

IP proto 2, TTL 1, Router Alert. Snooping : le switch ne transmet un groupe qu'aux ports abonnés (sauf 224.0.0.0/24).

## PIM

| Élément | Valeur |
|---|---|
| Protocole | IP 103 ; 224.0.0.13 (Register et Register-Stop en unicast) |
| Hello | 30 s ; DR hold time 105 s |
| DR | priorité la plus haute (défaut 1), puis IP la plus haute ; envoie Register (FHR) et joins (LHR) |
| Assert (forwarder) | AD la plus basse vers la source, puis métrique, puis IP la plus haute |
| RPF | interface de la meilleure route unicast vers S (SPT) ou vers le RP (RPT) ; égalité → plus haute IP |
| DM | inondation + élagage, prunes expirés après 3 min |
| SM | joins explicites, RP obligatoire, SPT au premier paquet (Cisco) |

## Configuration (IOS, 📘)

```
ip multicast-routing
ip pim ssm default
ip pim rp-address 10.255.255.2                       ! RP statique
ip pim send-rp-announce Loopback0 scope 16           ! Auto-RP : candidat RP
ip pim send-rp-discovery Loopback0 scope 16          ! Auto-RP : mapping agent
ip pim autorp listener                               ! Auto-RP en mode sparse
ip pim bsr-candidate Loopback0                       ! BSR
ip pim rp-candidate Loopback0 [group-list ACL]       ! BSR : candidat RP
ip pim spt-threshold infinity                        ! rester sur le RPT
!
interface Ethernet0/2
 ip pim sparse-mode                                   ! (ou dense-mode)
 ip pim dr-priority 100
 ip igmp version 3
! côté hôte (simulation) :
 ip igmp join-group 239.1.1.1
 ip igmp join-group 232.1.1.1 source 172.16.30.50
```

## Vérification

| Commande | Pour voir |
|---|---|
| `show ip pim neighbor` · `show ip pim interface` | voisins, DR |
| `show ip pim rp mapping` · `show ip pim bsr-router` · `show ip pim rp-hash G` | RP |
| `show ip igmp interface` · `show ip igmp groups [detail]` | version, querier, abonnés |
| `show ip igmp snooping groups` | snooping (switch) |
| `show ip mroute [G]` | (*,G), (S,G), IIF, RPF nbr, OIL, flags (S, D, C, P, T, J, A, s) |
| `show ip rpf <source>` | interface et voisin RPF |
| `show ip pim tunnel` | tunnel de Register (FHR, RP) |
