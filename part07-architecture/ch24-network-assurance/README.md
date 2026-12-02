# Chapitre 24 — Network Assurance

| | |
|---|---|
| 📖 **Livre** | Chapitre 24 « Network Assurance » (p. 672-735) |
| 🎯 **Blueprint ENCOR v1.2** | 4.1 « Diagnose network problems using tools such as debugs, conditional debugs, traceroute, ping, SNMP, and syslog » · 4.2 « Configure and verify Flexible NetFlow » · 4.3 « Configure SPAN/RSPAN/ERSPAN » · 4.4 « Configure and verify IP SLA » · 4.5 « Describe Catalyst Center workflows… » |
| 🏷️ **Tags** | 🎯 tout le chapitre (4.5 : description ; les workflows d'IA de la v1.2 sont repris dans le module Δ) |
| ⏱️ **Durée** | Lecture ≈ 3 h · Labs ≈ 5 h · Lab examen 25 min |
| 🖥️ **Ressources EVE-NG** | 1 c8000v (4 Go) + 9 nœuds IOL ≈ 10 Go · **toolbox** (VM Ubuntu hors EVE-NG, [00-setup/03](../../00-setup/03-toolbox-ubuntu.md)) reliée par Cloud1 |
| ✅ **Prérequis** | Chapitres 5 (trunks), 8 (OSPF), 15 (suivi d'objets) · toolbox installée |

> Ici le routage est **fourni prêt** : on ne configure que des outils d'observation. La toolbox (192.168.250.10) joue le rôle de NMS : serveur syslog, récepteur de traps, collecteur NetFlow (nfdump) et destination ERSPAN. Sans toolbox, tout se configure quand même, mais tu ne vois que la moitié du résultat.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Topologie](#3-la-topologie) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation-automatique) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`lab/`](lab/) · [`lab/expected-outputs.md`](lab/expected-outputs.md) (sorties annotées) · [`checks.py`](checks.py)

---

## 1. Objectifs

- Exploiter `ping` et `traceroute` étendus (source, taille, DF, répétition, port, sondes).
- Lancer des debugs ciblés et conditionnels sans mettre un équipement à genoux.
- Configurer syslog (niveaux, tampon, serveur) et SNMP v2c et v3 (communautés, ACL, groupes, utilisateurs, traps).
- Configurer Flexible NetFlow (record, exporter, monitor) et lire le cache ; situer NetFlow traditionnel.
- Configurer SPAN, RSPAN et ERSPAN.
- Configurer des opérations IP SLA (ICMP, UDP jitter, HTTP) et piloter une route avec un objet suivi.
- Décrire Catalyst Center Assurance (santé, Network Time Travel, dépannage guidé).

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Network Diagnostic Tools : ping | 675-680 | Lab 1.1 · Ex. E1 |
| traceroute | 680-685 | Lab 1.1 · Ex. E2 |
| Debugging | 685-692 | Lab 1.2 |
| Conditional Debugging | 692-695 | Lab 1.2 |
| Simple Network Management Protocol (SNMP) | 695-701 | §4.2 · Lab 1.4 · Ticket T1 |
| syslog | 701-706 | §4.1 · Lab 1.3 · Ticket T2 |
| NetFlow and Flexible NetFlow | 706-716 | §4.3 · Lab 2.1 · Défi D2 · Ticket T3 |
| Switched Port Analyzer (SPAN) : local SPAN | 716-720 | §4.4 · Lab 2.2 · Ticket T6 |
| Remote SPAN (RSPAN) | 720-722 | Lab 2.2 · Ticket T4 |
| Encapsulated Remote SPAN (ERSPAN) | 722-724 | Lab 2.3 |
| IP SLA | 724-728 | Lab 2.4 · Ticket T5 |
| Cisco DNA Center Assurance | 728-734 | §4.5 · Défi D3 |

## 3. La topologie

![Topologie du chapitre 24](lab/topology.svg)

| Équipement | Rôle | Adresses |
|---|---|---|
| PC1, PC2 | postes du VLAN 10 | 172.16.10.11, .12 (passerelle .254 = R1) |
| SNIF1, SNIF2 | destinations SPAN / RSPAN (on capture leur lien dans EVE-NG) | sans adresse |
| SW1 / SW2 | accès / distribution | gestion 172.16.99.101 / .102 (VLAN 99) |
| R1 | passerelle du siège (sous-interfaces) | Lo0 10.255.255.1 · 10.1.4.1 |
| R4 (c8000v) | routeur WAN : FNF, ERSPAN, IP SLA | Lo0 10.255.255.4 · Gi1 10.1.4.4 · Gi2 10.4.5.4 · Gi3 10.4.6.4 · Gi4 **192.168.250.1** |
| R5 / R6 | FAI primaire / secours | Lo0 10.255.255.5 / .6 · Lo1 198.51.100.1 (anycast « Internet ») |
| Cloud1 | réseau de gestion hors bande | toolbox 192.168.250.10 |

> R4 Gi4 porte 192.168.250.1 : c'est la passerelle que la toolbox utilise pour joindre 10.0.0.0/8 et 172.16.0.0/12 (routes Netplan de [00-setup/03](../../00-setup/03-toolbox-ubuntu.md)).

**État de départ** : tout est joignable (OSPF R1-R4, statiques vers les FAI, route par défaut via R5 puis R6 en flottante). Aucun outil d'assurance n'est configuré.

```bash
python3 scripts/lab.py build part07-architecture/ch24-network-assurance --start
```

## 4. Les concepts en schémas

### 4.1 Les niveaux syslog

| Niveau | Mot-clé | Exemple |
|---|---|---|
| 0 | emergencies | système inutilisable |
| 1 | alerts | action immédiate requise |
| 2 | critical | condition critique |
| 3 | errors | erreur |
| 4 | warnings | avertissement |
| 5 | notifications | normal mais important (interface up/down) |
| 6 | informational | information (configuration modifiée…) |
| 7 | debugging | sorties de debug |

Un niveau choisi inclut tous les niveaux **inférieurs** (plus graves). Destinations : console, tampon (`logging buffered`), terminal (`terminal monitor`), serveur (`logging host` + `logging trap`).

### 4.2 SNMP

```mermaid
flowchart LR
    NMS["NMS (toolbox)<br/>manager"] -->|"Get / GetNext / GetBulk / Set<br/>UDP 161"| AG["Agent (routeur)<br/>MIB"]
    AG -->|"Trap / Inform<br/>UDP 162"| NMS
```

| Version | Sécurité | Niveau |
|---|---|---|
| v1, v2c | communauté en clair (RO / RW), protégée par une ACL | — |
| v3 | utilisateur | noAuthNoPriv · authNoPriv (MD5/SHA) · **authPriv** (+ chiffrement DES/3DES/AES) |

### 4.3 Flexible NetFlow

```mermaid
flowchart LR
    REC["flow record<br/>match = clés du flux<br/>collect = compteurs"] --> MON["flow monitor<br/>cache + timeouts"]
    EXP["flow exporter<br/>destination, UDP, v9 / IPFIX"] --> MON
    MON -->|"ip flow monitor … input/output"| IF["Interface"]
    MON --> COL["Collecteur<br/>(nfcapd sur la toolbox)"]
```

Flux = ensemble de paquets qui partagent les mêmes champs `match`. NetFlow traditionnel (v5, `ip flow ingress`) a des clés fixes ; Flexible NetFlow (v9, IPFIX) les rend configurables.

### 4.4 SPAN, RSPAN, ERSPAN

| | Source → destination | Transport | Configuration |
|---|---|---|---|
| SPAN local | ports / VLAN → port du même switch | aucun | `monitor session n source …` · `destination interface …` |
| RSPAN | switch source → switch destination | **VLAN RSPAN** (`remote-span`) sur les trunks | source → `destination remote vlan` ; destination ← `source remote vlan` |
| ERSPAN | équipement source → adresse IP | **GRE** routé | `monitor session n type erspan-source` · `erspan-id` · `ip address` · `origin ip address` |

Le port de destination SPAN ne transmet plus de trafic normal (sauf options `encapsulation replicate` et `ingress`).

### 4.5 Catalyst Center Assurance (ex-DNA Center)

| Fonction | Ce qu'elle apporte |
|---|---|
| Scores de santé (réseau, clients, applications) | état global d'un coup d'œil, filtres par site |
| Network Time Travel | « magnétoscope » du réseau : revoir l'état à un instant passé grâce à la télémétrie |
| 360° d'un client ou d'un équipement | recherche par nom, IP ou MAC ; chemin, événements, problèmes |
| Problèmes et remédiation guidée | détection par apprentissage automatique, étapes de correction proposées |
| Path Trace, capteurs, Intelligent Capture | trajet d'un flux à travers le réseau, tests actifs, captures sans fil |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — ping et traceroute étendus (📖 Network Diagnostic Tools)

1. Sur R1 : `ping 198.51.100.1 repeat 100`, puis `ping 198.51.100.1 source Loopback0 size 1500 repeat 10`. Que signifient `!`, `.`, `U`, `M` ?
2. Ping étendu interactif (`ping` puis Entrée) : active le bit DF et fais un *sweep* de 1400 à 1520 octets. Où s'arrête le succès, et pourquoi ?
3. `traceroute 198.51.100.1`, puis `traceroute 198.51.100.1 source Loopback0 probe 5 timeout 2 numeric`. Combien de sauts ? Quel FAI répond ?

### Lab 1.2 — Debug et debug conditionnel (📖 Debugging, Conditional Debugging)

1. Sur R1 : `logging buffered 64000 debugging`, `no logging console` (protège la console), puis `debug ip ospf hello`. Attends 20 s, `show logging`, puis `undebug all`.
2. Débogue les adjacences : `debug ip ospf adj`, puis `clear ip ospf process` (réponds `yes`). Repère les états DOWN → INIT → 2WAY → EXSTART → EXCHANGE → LOADING → FULL.
3. Debug **ciblé** : ACL 100 qui ne prend que le trafic entre 172.16.10.11 et 198.51.100.1, puis `debug ip packet 100 detail`. Lance un ping depuis PC1. Pourquoi ne voit-on que le trafic traité par le CPU ?
4. Debug **conditionnel** : `debug interface Ethernet0/1`, puis `debug ip ospf hello`. Seuls les Hello reçus ou envoyés sur e0/1 apparaissent. `show debugging` liste les conditions ; `undebug all` et `no debug interface Ethernet0/1` pour finir.

### Lab 1.3 — Syslog (📖 syslog)

Sur R1, R4, SW1 et SW2 : tampon local au niveau 7, serveur 192.168.250.10 au niveau 6, adresse source = Loopback0 (routeurs) ou Vlan99 (switchs). Fais un `shutdown` / `no shutdown` sur une interface et retrouve le message dans `show logging` **et** sur la toolbox (`tail -f /var/log/netcorp/10.255.255.4.log`).

<details>
<summary>💡 Solution (R4)</summary>

```
logging buffered 64000 debugging
logging host 192.168.250.10
logging trap informational
logging source-interface Loopback0
```
</details>

### Lab 1.4 — SNMP v2c et v3 (📖 SNMP)

Sur R1 et R4 :
1. ACL standard `SNMP-MGMT` qui n'autorise que 192.168.250.10 ; communauté `NETCORP-RO` en lecture seule liée à l'ACL.
2. Vue `V3-VIEW` (iso), groupe `NETCORP-V3` en v3 **priv**, utilisateur `noc` (SHA `NetCorpAuth1`, AES 128 `NetCorpPriv1`).
3. Traps `linkdown`, `linkup` et `config` vers 192.168.250.10 en v2c, source Loopback0.

Depuis la toolbox :

```bash
snmpwalk -v2c -c NETCORP-RO 10.255.255.4 1.3.6.1.2.1.1          # system
snmpwalk -v3 -l authPriv -u noc -a SHA -A NetCorpAuth1 -x AES -X NetCorpPriv1 10.255.255.4 ifDescr
tail -f /var/log/netcorp/snmptraps.log                            # puis shut / no shut sur R4
```

<details>
<summary>💡 Solution</summary>

```
ip access-list standard SNMP-MGMT
 permit 192.168.250.10
snmp-server community NETCORP-RO RO SNMP-MGMT
snmp-server view V3-VIEW iso included
snmp-server group NETCORP-V3 v3 priv read V3-VIEW access SNMP-MGMT
snmp-server user noc NETCORP-V3 v3 auth sha NetCorpAuth1 priv aes 128 NetCorpPriv1
snmp-server trap-source Loopback0
snmp-server enable traps snmp linkdown linkup
snmp-server enable traps config
snmp-server host 192.168.250.10 version 2c NETCORP-RO
```

L'utilisateur v3 n'apparaît pas dans la running-config : `show snmp user`.
</details>

Validation : `python3 scripts/lab.py check part07-architecture/ch24-network-assurance --level 1`

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Flexible NetFlow sur R4 (📖 NetFlow and Flexible NetFlow)

Crée le record `NETCORP-REC` (clés : protocole, adresses, ports, interface d'entrée ; compteurs octets et paquets, horodatages), l'exporter `NETCORP-EXP` (192.168.250.10, UDP 2055, NetFlow v9, source Gi4) et le monitor `NETCORP-MON` (timeout actif 60 s), appliqué en entrée sur Gi1, Gi2 et Gi3. Génère du trafic depuis PC1, puis :

```
show flow record NETCORP-REC
show flow exporter NETCORP-EXP statistics
show flow monitor NETCORP-MON cache format table
```

Sur la toolbox : `nfdump -R /var/cache/nfdump/netcorp -s srcip/bytes` (nfcapd écrit un nouveau fichier chaque minute).

### Lab 2.2 — SPAN et RSPAN (📖 SPAN, RSPAN)

1. SW1 : session 1 qui copie Et0/1 (PC1, deux sens) vers Et0/3 (SNIF1). Capture le lien SNIF1 dans EVE-NG pendant un ping de PC1.
2. RSPAN : VLAN 900 `remote-span` sur SW1 et SW2, autorisé sur le trunk SW1-SW2 ; SW1 copie Et0/2 (PC2, réception) vers le VLAN 900 ; SW2 renvoie le VLAN 900 vers Et0/3 (SNIF2).

<details>
<summary>💡 Solution</summary>

SW1 :
```
vlan 900
 name RSPAN
 remote-span
interface Ethernet0/0
 switchport trunk allowed vlan add 900
monitor session 1 source interface Ethernet0/1 both
monitor session 1 destination interface Ethernet0/3
monitor session 2 source interface Ethernet0/2 rx
monitor session 2 destination remote vlan 900
```
SW2 :
```
vlan 900
 name RSPAN
 remote-span
interface Ethernet0/0
 switchport trunk allowed vlan add 900
monitor session 1 source remote vlan 900
monitor session 1 destination interface Ethernet0/3
```
</details>

### Lab 2.3 — ERSPAN vers la toolbox (📖 ERSPAN)

Sur R4 : session ERSPAN qui envoie le trafic **reçu** sur Gi1 vers 192.168.250.10, ERSPAN ID 100, origine 192.168.250.1. Sur la toolbox : `sudo tcpdump -ni ens19 -w /tmp/erspan.pcap ip proto 47`, ping depuis PC1, puis ouvre le fichier dans Wireshark.

<details>
<summary>💡 Solution</summary>

```
monitor session 1 type erspan-source
 source interface GigabitEthernet1 rx
 no shutdown
 destination
  erspan-id 100
  ip address 192.168.250.10
  origin ip address 192.168.250.1
```
</details>

### Lab 2.4 — IP SLA et suivi (📖 IP SLA)

1. Opération 1 : ICMP vers 10.255.255.5 (Lo0 de R5) depuis Gi2, toutes les 5 s. Opération 2 : UDP jitter vers 10.255.255.6:17000 (R6 doit être *responder*). Opération 3 : HTTP GET `http://10.255.255.5/` toutes les 60 s. Planifie-les pour toujours.
2. `track 1 ip sla 1 reachability` (délai down 5 s, up 10 s) et route par défaut via 10.4.5.5 liée au track ; la route via 10.4.6.6 (distance 250) reste en secours.
3. Coupe R5 e0/0. Combien de temps avant que la route par défaut bascule ? Rétablis.

```
show ip sla configuration 1
show ip sla statistics
show track 1
show ip route 0.0.0.0
```

Toute la solution est dans [`lab/solutions/`](lab/solutions/).

## 7. Niveau 3 — défis

**D1 — Un debug sûr.** Écris la séquence complète pour déboguer en production les paquets d'un seul hôte sur un routeur chargé, sans risque pour la console, puis tout nettoyer.

**D2 — NetFlow traditionnel.** Sur R1 (IOL), essaie la configuration du livre : `ip flow-export version 9`, `ip flow-export destination 192.168.250.10 2055`, `ip flow ingress` sur e0/1, et `ip flow-top-talkers`. L'image l'accepte-t-elle ? Sinon, refais l'équivalent en Flexible NetFlow.

**D3 — Catalyst Center.** Dans le sandbox *Catalyst Center Always-On* de Cisco DevNet (developer.cisco.com → Sandbox), retrouve la santé globale du réseau, un équipement en mauvaise santé et ses problèmes. Associe chaque écran à une fonction du §4.5.

<details>
<summary>✅ Pistes</summary>

- **D1** : `no logging console`, `logging buffered 64000 debugging`, ACL étroite, `debug ip packet <acl> detail` (ou une condition `debug interface`), lecture par `show logging`, puis `undebug all` et suppression de l'ACL.
- **D2** : IOS XE a abandonné la commande `ip flow` traditionnelle sur la plupart des plates-formes : si elle est refusée, crée un record, un exporter et un monitor comme au Lab 2.1.
- **D3** : Assurance > Health ; Device 360 ; Issues avec étapes suggérées ; le curseur temporel = Network Time Travel.
</details>

## 8. Wireshark

| # | Point de capture | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | lien SW1 e0/3 – SNIF1 | `icmp` | ping PC1 → 198.51.100.1 | copies des Echo Request **et** Reply de PC1 (session both) ; aucun BPDU ni CDP (non copiés par défaut) |
| W2 | lien SW1 e0/0 – SW2 e0/0 | `vlan.id == 900` | ping vers PC2 | trames étiquetées VLAN 900 qui transportent le trafic **reçu** de PC2 (rx seulement : les Echo Reply de PC2, pas les Request qui lui arrivent) |
| W3 | toolbox, fichier `/tmp/erspan.pcap` | `erspan` ; colonne `erspan.spanid` | ping PC1 → 198.51.100.1 | GRE (protocole 47, type 0x88BE) → en-tête ERSPAN (ID 100, version I) → trame Ethernet d'origine, lisible |
| W4 | lien R4 Gi4 – Cloud1 | `cflow` puis `syslog` puis `snmp` (ou `udp.port == 2055 \|\| udp.port == 514 \|\| udp.port == 162`) | trafic + shut/no shut | NetFlow v9 : d'abord des *Template FlowSet* (ID 0) puis des *Data FlowSet* ; syslog (UDP 514) avec facilité/sévérité ; traps SNMPv2c (UDP 162) avec l'OID linkDown et ifIndex |
| W5 | lien R4 Gi3 – R6 | `udp.port == 1967 \|\| udp.port == 17000` | opération udp-jitter | contrôle IP SLA (UDP 1967, négociation avec le responder) puis rafales de 10 paquets UDP vers le port 17000 toutes les 20 ms |
| W6 | lien R4 Gi2 – R5 | `icmp && ip.dst == 10.255.255.5` + colonne `frame.time_delta_displayed` | — | les sondes ICMP de l'opération 1 toutes les 5 s (frequency) : c'est ce rythme qui borne le temps de détection |

> **Procédure.** La toolbox voit tout ce qui sort de R4 Gi4 : une seule capture sur `ens19` (`sudo tcpdump -ni ens19 -w /tmp/mgmt.pcap`) suffit pour W3 et W4. Pour les sessions SPAN, la capture EVE-NG se fait sur le lien du SNIFx.

## 9. Exercices papier

**E1 — ping.** Que signifient `.`, `U`, `M`, `Q` ? Pourquoi un ping de 1500 octets avec DF peut-il échouer alors que le ping par défaut réussit ?

**E2 — traceroute.** Un traceroute affiche des `*` au saut 3 puis atteint la destination. Problème ?

**E3 — syslog.** Avec `logging trap warnings`, quels niveaux sont envoyés au serveur ?

**E4 — SNMP.** Quel niveau de sécurité SNMPv3 chiffre les données ? Pourquoi lier une communauté v2c à une ACL ?

**E5 — FNF.** Dans un record, différence entre `match` et `collect` ? Que se passe-t-il si l'on ajoute `match ipv4 tos` ?

**E6 — SPAN.** Quelle variante pour copier le trafic d'un port vers un analyseur : a) sur le même switch ; b) sur un autre switch du même campus en L2 ; c) dans un autre site routé ?

**E7 — IP SLA.** Quelle opération mesure la gigue et que faut-il sur la cible ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : `.` délai dépassé, `U` destination injoignable, `M` fragmentation nécessaire avec DF positionné, `Q` source quench. Un lien du chemin a un MTU inférieur : avec DF, le paquet ne peut pas être fragmenté.
- **E2** : pas forcément : le routeur du saut 3 peut limiter ou ne pas envoyer les ICMP Time Exceeded. Le trafic passe.
- **E3** : niveaux 0 à 4.
- **E4** : authPriv. Pour que seules les stations de gestion puissent l'utiliser (la communauté circule en clair).
- **E5** : `match` définit les clés qui distinguent les flux ; `collect` les informations relevées. Ajouter une clé crée un flux distinct par valeur de ToS.
- **E6** : a) SPAN local ; b) RSPAN ; c) ERSPAN.
- **E7** : UDP jitter ; la cible doit être un *responder* IP SLA (`ip sla responder`).
</details>

## 10. Tickets de dépannage

État de départ : **solution du niveau 2**.

```bash
python3 scripts/lab.py push  part07-architecture/ch24-network-assurance solutions
python3 scripts/lab.py break part07-architecture/ch24-network-assurance T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « Le NMS n'interroge plus R1 en SNMP (délai dépassé) ; R4 répond. » | ⭐⭐ |
| **T2** | « Plus aucun journal de R4 n'arrive sur le serveur syslog ; `show logging` sur R4 en contient. » | ⭐ |
| **T3** | « Le collecteur ne voit plus les flux sortant du siège, seulement le trafic de retour. » | ⭐⭐ |
| **T4** | « L'analyseur branché sur SW2 (SNIF2) ne reçoit plus rien. » | ⭐⭐ |
| **T5** | « Tout le trafic Internet passe par le FAI de secours alors que le primaire fonctionne. » | ⭐⭐ |
| **T6** | « Sur SNIF1, on ne voit plus que les réponses aux pings de PC1. » | ⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : l'ACL `SNMP-MGMT` de R1 autorise 192.168.250.11 au lieu de .10. Correction : `ip access-list standard SNMP-MGMT`, `no permit 192.168.250.11`, `permit 192.168.250.10`.
- **T2** : `logging trap emergencies` : seuls les messages de niveau 0 partent. Correction : `logging trap informational`.
- **T3** : le monitor a été retiré de Gi1. Correction : `ip flow monitor NETCORP-MON input` sur Gi1.
- **T4** : le VLAN 900 a été retiré du trunk SW1 e0/0. Correction : `switchport trunk allowed vlan add 900`.
- **T5** : l'opération IP SLA 1 vise 10.255.255.55, injoignable : le track est Down et la route primaire retirée. Correction : recréer `ip sla 1` vers 10.255.255.5 et la replanifier.
- **T6** : la source de la session 1 est en `tx` seulement. Correction : `monitor session 1 source interface Ethernet0/1 both`.
</details>

## 11. Validation automatique

```bash
python3 scripts/lab.py check part07-architecture/ch24-network-assurance
```

À vérifier à la main sur la toolbox : journaux dans `/var/log/netcorp/`, traps dans `snmptraps.log`, flux dans `nfdump`, paquets GRE de l'ERSPAN.

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 24` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Options utiles d'un ping étendu ?
2. Comment traceroute découvre-t-il les sauts ?
3. Pourquoi désactiver la journalisation console avant un debug ?
4. Qu'est-ce qu'un debug conditionnel ?
5. Les 8 niveaux syslog ?
6. SNMP : ports, opérations, différence trap / inform ?
7. Trois niveaux de sécurité SNMPv3 ?
8. Les trois objets de Flexible NetFlow ?
9. Différence entre RSPAN et ERSPAN ?
10. Qu'est-ce qu'un IP SLA responder ?
11. Qu'est-ce que Network Time Travel ?

<details>
<summary>✅ Réponses</summary>

1. Répétition, taille, source, DF, timeout, balayage de tailles, ToS, VRF.
2. En envoyant des sondes avec un TTL croissant : chaque routeur qui atteint TTL 0 renvoie un ICMP Time Exceeded.
3. La console est lente : une rafale de messages peut saturer le CPU et rendre l'équipement inaccessible.
4. Un debug limité par une condition (interface, adresse, utilisateur…) pour ne voir que ce qui concerne un élément.
5. 0 emergencies, 1 alerts, 2 critical, 3 errors, 4 warnings, 5 notifications, 6 informational, 7 debugging.
6. UDP 161 (requêtes) et 162 (traps). Get, GetNext, GetBulk, Set, Trap, Inform. Un inform est acquitté par le NMS, un trap non.
7. noAuthNoPriv, authNoPriv, authPriv.
8. Flow record, flow exporter, flow monitor (appliqué à une interface).
9. RSPAN transporte les copies dans un VLAN dédié sur des trunks (L2) ; ERSPAN les encapsule dans GRE et les route vers une adresse IP.
10. Un équipement qui répond aux opérations IP SLA qui l'exigent (UDP jitter…) et horodate les paquets.
11. La possibilité de revoir l'état du réseau et des clients à un instant passé dans Catalyst Center Assurance.
</details>

**Checklist** — je sais :

- [ ] utiliser ping et traceroute étendus pour localiser un problème ;
- [ ] déboguer sans risque, avec une ACL ou une condition ;
- [ ] configurer syslog et SNMP v2c / v3 et vérifier la réception ;
- [ ] configurer Flexible NetFlow et lire le cache et le collecteur ;
- [ ] configurer SPAN, RSPAN et ERSPAN ;
- [ ] configurer IP SLA et une route suivie ;
- [ ] décrire Catalyst Center Assurance.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 23 — Fabric Technologies](../ch23-fabric/README.md)
- ➡️ [Chapitre 25 — Secure Network Access Control](../../part08-security/ch25-network-access-control/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **30 minutes**. Quatre items du domaine 4 (4.1 à 4.4) en une passe. Corrigé après `check --level 4`.

**État de départ** : `python3 scripts/lab.py push part07-architecture/ch24-network-assurance solutions`, toolbox allumée.

**Contexte.** Le NOC de NetCorp demande des mesures supplémentaires et un durcissement de la supervision, **sans toucher** à ce qui existe.

**Exigences**

1. **FNF** : second moniteur `TOPTALK-MON` sur R4, appliqué en **sortie** de Gi2 (vers le FAI primaire), avec un record `TOPTALK-REC` (clés : adresse source, adresse destination, port destination ; compteurs : octets et paquets *long*) et un exporteur `TOPTALK-EXP` vers 192.168.250.10 **UDP 9995 en IPFIX**, source Gi4.
2. **SPAN** : la session 1 de SW1 doit désormais copier **tout le VLAN 10** (deux sens) vers SNIF1, au lieu du seul port de PC1. La session RSPAN reste inchangée.
3. **Syslog** : SW1 et SW2 envoient à la toolbox **seulement** les messages de sévérité ≤ 4 (warnings), avec l'adresse source Vlan99 ; leur tampon local reste au niveau 7.
4. **SNMP** : sur R1 et R4, renseigner `location` (`NetCorp-HQ`) et `contact` (`noc@netcorp.example`) ; la communauté v2c ne doit permettre **que la lecture** (vérifier) ; activer les traps OSPF de changement d'état de voisin.
5. **IP SLA** : la route de secours via R6 (10.4.6.6, AD 250) ne doit être installée que si R6 répond : opération 10 (ICMP vers 10.255.255.6, source Gi3, toutes les 10 s), objet `track 10`, et la route de secours liée à cet objet. La route principale (track 1) ne change pas.
6. **Debug (par écrit)** : donne la séquence exacte de commandes pour voir sur R1 **uniquement** les paquets ICMP entre PC2 (172.16.10.12) et 198.51.100.1, sans risque pour la console, puis pour tout arrêter proprement.
7. **Interprétation (par écrit)** : dans `show ip sla statistics 2`, « Number of Latency one-way Samples: 0 » alors que la gigue est mesurée : pourquoi, et que manque-t-il ?

**Contraintes**

- C1 : ne pas supprimer ni modifier `NETCORP-MON`, la session 2 de SW1, la session 1 de SW2, ni l'opération 1.
- C2 : aucun `debug` laissé actif.
- C3 : pas de communauté RW.

**Grille (10 points)** : FNF (2) · SPAN VLAN (1) · syslog niveau 4 + source (1) · SNMP (1) · IP SLA + route de secours suivie (2) · debug écrit (2) · interprétation (1).

```bash
python3 scripts/lab.py check part07-architecture/ch24-network-assurance --level 4
```

<details>
<summary>✅ Corrigé</summary>

```
! R4
flow record TOPTALK-REC
 match ipv4 source address
 match ipv4 destination address
 match transport destination-port
 collect counter bytes long
 collect counter packets long
flow exporter TOPTALK-EXP
 destination 192.168.250.10
 source GigabitEthernet4
 transport udp 9995
 export-protocol ipfix
flow monitor TOPTALK-MON
 record TOPTALK-REC
 exporter TOPTALK-EXP
 cache timeout active 60
interface GigabitEthernet2
 ip flow monitor TOPTALK-MON output
ip sla 10
 icmp-echo 10.255.255.6 source-interface GigabitEthernet3
 frequency 10
ip sla schedule 10 life forever start-time now
track 10 ip sla 10 reachability
no ip route 0.0.0.0 0.0.0.0 10.4.6.6 250
ip route 0.0.0.0 0.0.0.0 10.4.6.6 250 track 10
! SW1
no monitor session 1 source interface Ethernet0/1
monitor session 1 source vlan 10 both
monitor session 1 destination interface Ethernet0/3
! SW1 et SW2
logging trap warnings
logging source-interface Vlan99
! R1 et R4
snmp-server location NetCorp-HQ
snmp-server contact noc@netcorp.example
snmp-server enable traps ospf state-change
```

- **6 (debug)** : `logging buffered 64000 debugging` · `no logging console` (ou `logging console warnings`) · `access-list 150 permit icmp host 172.16.10.12 host 198.51.100.1` · `access-list 150 permit icmp host 198.51.100.1 host 172.16.10.12` · `debug ip packet 150 detail` · `show logging` · `undebug all` · `no access-list 150` (facultatif) · `logging console` si tu l'avais retiré. Bonus : `debug condition interface Ethernet0/0.10` restreint encore.
- **7** : la latence à sens unique exige des horloges **synchronisées** (NTP) entre R4 et le responder R6 ; la gigue et le RTT, eux, n'ont besoin que des horodatages relatifs. Il manque `ntp server` sur R4 et R6 (chapitre 15).
- **Exigence 5** : sans suivi, la flottante est toujours « prête » même si R6 est en panne (l'interface Gi3 reste up) ; avec `track 10`, une double panne devient visible immédiatement (`show ip route 0.0.0.0` → aucune route). `show track 10` : `Reachability is Up`.
- **Pièges** : `ip flow monitor … input` au lieu de `output` ; oublier `export-protocol ipfix` (v9 par défaut) ; `logging trap 4` = `warnings` (accepté) ; une session SPAN ne peut pas mélanger sources « interface » et « vlan » : retirer la source port d'abord.
</details>
