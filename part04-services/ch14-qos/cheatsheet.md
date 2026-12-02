# Cheatsheet — Chapitre 14 : QoS

## Repères

| Élément | Valeur |
|---|---|
| Latence (G.114) | ≤ 150 ms temps réel (dégradation réelle > 200 ms), ≤ 400 ms toujours |
| Sérialisation | taille (bits) / débit (b/s) — 1 500 o à 1 Gb/s = 12 µs |
| Tampon de gigue | ≈ 30 ms |
| Modèles | best effort · IntServ (RSVP, par flux) · DiffServ (par classe, par saut) |
| PCP / CoS | 3 bits dans 802.1Q (+ DEI 1 bit, VLAN 12 bits) |
| DSCP | 6 bits du champ DS (+ 2 bits ECN) ; ToS = DSCP × 4 |
| AF*xy* | 8x + 2y ; x = classe 1-4, y = rejet 1-3 |
| EF / CS1 / CS6 | 46 / 8 (scavenger) / 48 (routage) |
| Wi-Fi | Platinum EF/5 · Gold AF41/4 · Silver 0/0 (défaut) · Bronze AF11/1 |

## MQC

```
class-map match-all VOICE             ! match-all (défaut) = ET, match-any = OU
 match dscp ef
class-map match-any CRITICAL
 match dscp af21 af22 af23
 match access-group name ACL-SERVERS
 match protocol http                   ! NBAR2
!
policy-map MARK-PC                     ! entrée : marquage + policers
 class SCAVENGER-IN
  set dscp cs1
  police 64000 conform-action transmit exceed-action drop                           ! 1R2C
 class CRITICAL-IN
  police cir 256000 pir 512000 conform-action set-dscp-transmit af21 \
   exceed-action set-dscp-transmit af22 violate-action set-dscp-transmit af23      ! trTCM
 class class-default
  set dscp default
!
policy-map WAN-QUEUING                 ! enfant : files
 class VOICE
  priority percent 30                  ! LLQ (policée en congestion)
 class CRITICAL
  bandwidth remaining percent 50
  random-detect dscp-based             ! WRED
 class class-default
  bandwidth remaining percent 45
  fair-queue
policy-map WAN-SHAPER                  ! parent : lissage
 class class-default
  shape average 1000000
  service-policy WAN-QUEUING
!
interface Ethernet0/2
 service-policy output WAN-SHAPER
```

## Policers

| | Seaux | Couleurs | Paramètres | Ordre des tests |
|---|---|---|---|---|
| 1R2C | 1 | conform / exceed | CIR, Bc | — |
| srTCM (RFC 2697) | 2 (Be = surplus de Bc) | + violate | CIR, Bc, Be | conform → exceed → violate |
| trTCM (RFC 2698) | 2 (CIR et PIR) | + violate | CIR, PIR, Bc, Be | violate → exceed → conform |

- Tc = Bc / CIR × 1 000 (ms) · Bc par défaut = max(1 500 o, CIR/32) · Be par défaut = Bc (srTCM) ou max(1 500, PIR/32) (trTCM).
- Policer : jette/remarque, entrée ou sortie. Lisseur : met en file, **sortie seulement**.

## Règles CBWFQ

- `random-detect`, `fair-queue` → exigent `bandwidth` ou `shape` dans la classe (sauf class-default).
- `queue-limit` → exige `bandwidth`, `shape` ou `priority`.
- `priority` est incompatible avec `random-detect`, `shape`, `fair-queue`, `bandwidth` dans la même classe.
- `bandwidth` (kbps ou percent) + `priority` non policée dans la même politique : interdit ; `bandwidth remaining` : autorisé.
- Un seul type de `bandwidth` par politique ; somme ≤ 100 %.

## Vérification

`show class-map` · `show policy-map NOM` (Bc/Be calculés) · `show policy-map interface X [input|output]` (compteurs par classe, conform/exceed/violate, file prioritaire, WRED, drops)
