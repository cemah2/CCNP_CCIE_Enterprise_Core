# Chapitre 15 — Sorties de référence annotées

État : `lab/solutions/` (NTP hiérarchique R4 → R3 → R1/R2 avec pairs, objets suivis, HSRPv2 VLAN 10, VRRPv3 VLAN 20, NAT statique + PAT sur R3).

---

## 1. `show ntp associations` — R1

```
  address         ref clock       st   when   poll reach  delay  offset   disp
*~10.255.255.3    203.0.113.6      2     34     64   377  1.000   0.512  1.204      ► * = source retenue (sys.peer) ; ~ = configurée ; st 2 ; reach 377 = 8 derniers échanges OK
+~10.255.255.2    10.255.255.3     3     12     64   377  1.000   0.301  1.108      ► + = candidate (le pair R2) ; sa référence est R3
 * sys.peer, # selected, + candidate, - outlyer, x falseticker, ~ configured
```

► `reach` est un registre à décalage octal : 377 = 11111111 ; 376 = un échec récent ; 0 = rien ne répond (ticket T6, mauvaise clé, ACL). `when` < `poll` : prochain échange dans `poll − when` s.

## 2. `show ntp status` — R1

```
Clock is synchronized, stratum 3, reference is 10.255.255.3                          ► strate = celle du serveur + 1 (R4 = 1, R3 = 2, R1 = 3)
nominal freq is 250.0000 Hz, actual freq is 250.0002 Hz, precision is 2**10
ntp uptime is 182300 (1/100 of seconds), resolution is 4000
reference time is E9A1B2C3.4D5E6F70 (10:12:33.302 UTC Tue Dec 2 2026)
clock offset is 0.5120 msec, root delay is 2.00 msec
root dispersion is 12.10 msec, peer dispersion is 1.20 msec
loopfilter state is 'CTRL' (Normal Controlled Loop), drift is 0.000000008 s/s
system poll interval is 64, last update was 34 sec ago.
```

► `Clock is unsynchronized, stratum 16` = aucune source valide (serveur injoignable, clé, strate du serveur ≥ 15, ou tout simplement pas encore convergé : compte 5 à 10 min).

## 3. `show ntp associations detail | include authenticated|configured|master` — R1 (Lab 1.6)

```
10.255.255.3 configured, authenticated, our_master, sane, valid, stratum 2         ► authenticated : signature MD5 valide (clé 1) ; our_master = source retenue
10.255.255.2 configured, authenticated, selected, sane, valid, stratum 3
```

Avec une mauvaise clé : `configured, insane, invalid, unsynced, stratum 16` — l'association existe mais aucun échantillon n'est accepté.

## 4. `show track` — R1

```
Track 1
  Interface Ethernet0/1 line-protocol
  Line protocol is Up                                                               ► l'objet suivi par HSRP (decrement 20)
    3 changes, last change 00:05:12
  Tracked by:
    HSRP Ethernet0/0.10 10                                                          ► qui s'en sert
Track 2
  IP route 0.0.0.0 0.0.0.0 reachability                                             ► la route par défaut (OSPF, annoncée par R3)
  Reachability is Up (OSPF)
    1 change, last change 00:40:02
  First-hop interface is Ethernet0/1
```

► Après `shutdown` de e0/1 : `%TRACK-6-STATE: 1 interface Et0/1 line-protocol Up -> Down` puis, quelques secondes plus tard, l'objet 2 passe Down (la route par défaut arrive par e0/1… à moins que l'OSPF ne la fournisse aussi via le VLAN par R2 : vérifie avant de prédire). Le défi D1 suit l'objet 2 plutôt que l'interface : il détecte aussi une panne **au-delà** de l'uplink.

## 5. `show standby brief` — R1 et R2 (VLAN 10)

```
                     P indicates configured to preempt.
                     |
Interface   Grp  Pri P State   Active          Standby         Virtual IP
Et0/0.10    10   110 P Active  local           172.16.10.3     172.16.10.254       ► R1 : actif, priorité 110, préemption configurée
```

```
Et0/0.10    10   100 P Standby 172.16.10.2     local           172.16.10.254       ► R2 : standby
```

Pendant la panne de l'uplink de R1 (`shutdown` e0/1) : R1 passe à 110 − 20 = **90** < 100 → R2 (preempt) devient actif ; au retour, R1 remonte à 110 et **reprend** la main grâce à sa propre préemption. Avec `decrement 5`, R1 resterait à 105 > 100 : **pas de bascule**, le trafic du VLAN 10 serait envoyé à un routeur sans uplink.

## 6. `show standby Ethernet0/0.10` — R1 (extrait)

```
Ethernet0/0.10 - Group 10 (version 2)                                               ► HSRPv2 : groupes 0-4095, 224.0.0.102, timers en ms, IPv6
  State is Active
    2 state changes, last state change 00:07:41
  Virtual IP address is 172.16.10.254
  Active virtual MAC address is 0000.0c9f.f00a (MAC In Use)                         ► v2 : 0000.0C9F.Fxxx, xxx = groupe en hexa (10 = 00A) ; v1 : 0000.0C07.ACxx
    Local virtual MAC address is 0000.0c9f.f00a (v2 default)
  Hello time 3 sec, hold time 10 sec                                                ► défauts HSRP ; Lab 2.1 : msec 250 / 750
    Next hello sent in 1.456 secs
  Preemption enabled
  Active router is local
  Standby router is 172.16.10.3, priority 100 (expires in 9.072 sec)
  Priority 110 (configured 110)
    Track object 1 state Up decrement 20                                            ► le lien avec le suivi d'objet
  Group name is "hsrp-Et0/0.10-10" (default)
```

Sur PC1, `show arp` : `172.16.10.254  0000.0c9f.f00a` — les hôtes ne voient que la MAC virtuelle ; à la bascule, le nouveau routeur actif envoie un ARP gratuit pour mettre à jour la table MAC des switchs.

## 7. `show vrrp brief` — R2 (VLAN 20, VRRPv3)

```
Interface          Grp A-F Pri Time Own Pre State   Master addr/Group addr
Et0/0.20            20 IPv4 110    0  N   Y  MASTER 172.16.20.3(local) 172.16.20.254      ► Pre = Y par DÉFAUT en VRRP (différence avec HSRP)
```

► VRRP : maître/backup, MAC virtuelle `0000.5E00.01xx` (groupe 20 = 0x14 → 0000.5E00.0114), annonces toutes les 1 s vers 224.0.0.18 (protocole IP 112, pas UDP), préemption activée d'office. VRRPv3 (`fhrp version vrrp v3`) ajoute IPv6 et les timers en centisecondes. R2 est maître du VLAN 20 et R1 actif du VLAN 10 : partage de charge par VLAN (et alignement avec la racine STP, chapitre 22).

## 8. `show glbp brief` — R1 (Lab 2.2)

```
Interface   Grp  Fwd Pri State    Address         Active router   Standby router
Et0/0.10    10   -   110 Active   172.16.10.254   local           172.16.10.3        ► ligne du groupe : R1 est AVG (répond aux ARP)
Et0/0.10    10   1   -   Active   0007.b400.0a01  local           -                  ► AVF 1 : MAC virtuelle 0007.B400.<groupe><forwarder>
Et0/0.10    10   2   -   Listen   0007.b400.0a02  172.16.10.3     -                  ► AVF 2 : tenu par R2 ; R1 écoute (il le reprendrait en cas de panne)
```

► L'AVG distribue les MAC des AVF aux clients, en round-robin par défaut : `clear arp` + ping sur PC1 donne tantôt `0a01`, tantôt `0a02`. `load-balancing weighted` avec `weighting 20/80` : R2 reçoit 4 fois plus de clients. Les deux routeurs transmettent **en même temps** : c'est la différence avec HSRP/VRRP (un seul actif par groupe).

## 9. `show ip nat translations` — R3 (NAT statique + PAT)

```
Pro Inside global      Inside local       Outside local      Outside global
--- 203.0.113.80       172.16.10.11       ---                ---                     ► statique : présente en permanence, sans trafic
icmp 203.0.113.80:1    172.16.10.11:1     198.51.100.1:1     198.51.100.1:1          ► une entrée par flux de PC1 (le statique crée aussi des entrées détaillées)
icmp 203.0.113.1:3     172.16.20.11:3     198.51.100.1:3     198.51.100.1:3          ► PAT : PC2 partage 203.0.113.1 (adresse de e0/2) ; l'identifiant ICMP joue le rôle du port
icmp 203.0.113.1:4     10.255.255.1:4     198.51.100.1:4     198.51.100.1:4          ► R1 Lo0, même adresse publique, identifiant différent
```

► Vocabulaire à maîtriser : *inside local* (adresse privée réelle), *inside global* (adresse publique vue d'Internet), *outside local* (adresse du distant vue de l'intérieur), *outside global* (adresse réelle du distant). Sans NAT outside, les deux « outside » sont identiques.

## 10. `show ip nat statistics` et `debug ip nat` — R3

```
Total active translations: 4 (1 static, 3 dynamic; 3 extended)                    ► extended = avec ports (PAT)
Outside interfaces:
  Ethernet0/2
Inside interfaces:
  Ethernet0/0, Ethernet0/1                                                          ► les deux côtés doivent être déclarés : oubli = aucune traduction
Hits: 1203  Misses: 9                                                               ► Misses = nouvelles traductions créées
Dynamic mappings:
-- Inside Source
[Id: 2] access-list ACL-NAT interface Ethernet0/2 refcount 3                        ► la règle PAT (overload)
```

```
NAT*: s=172.16.20.11->203.0.113.1, d=198.51.100.1 [12]                              ► sens aller : la source est traduite
NAT*: s=198.51.100.1, d=203.0.113.1->172.16.20.11 [12]                              ► retour : la destination est retraduite
```

Lab 2.4 (pool de 2 adresses, 3 sources) : la troisième source n'obtient aucune traduction (`debug ip nat` : `translation failed`), jusqu'à expiration (24 h par défaut pour les dynamiques, `ip nat translation timeout`) ou `clear ip nat translation *`.

## 11. NAT outside (Lab 2.6) — `show ip nat translations`

```
Pro Inside global      Inside local       Outside local      Outside global
--- ---                ---                172.16.99.1        198.51.100.1            ► le serveur distant 198.51.100.1 est VU de l'intérieur comme 172.16.99.1
```

`add-route` installe `S 172.16.99.1/32` vers l'interface outside : sans elle, R3 ne saurait pas router 172.16.99.1 (qui n'existe nulle part). Cas d'usage : chevauchement d'adresses entre deux entreprises fusionnées, ou masquage d'un partenaire.
