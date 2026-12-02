# 08 — Glossaire FR ↔ EN des termes d'examen

L'examen est en anglais, le workbook en français. Ce glossaire fixe la correspondance des termes que les énoncés ENCOR emploient, pour ne jamais hésiter sur un mot le jour J. Il est classé par partie du livre ; les termes marqués ⚠️ sont des faux amis ou des termes que l'on traduit souvent mal.

## Partie I-II — Forwarding et couche 2

| Anglais (examen) | Français (workbook) | Remarque |
|---|---|---|
| broadcast domain / collision domain | domaine de diffusion / de collision | |
| access port / trunk port | port d'accès / port trunk | « trunk » ne se traduit pas |
| native VLAN | VLAN natif | trafic non étiqueté sur un trunk |
| allowed VLANs | VLAN autorisés | ≠ VLAN **actifs** (`show interfaces trunk`) |
| tagging / untagged | étiquetage / non étiqueté | |
| MAC address table (CAM) | table d'adresses MAC | |
| flooding | inondation | ⚠️ pas « diffusion » : unicast inconnu inondé |
| ARP cache / ARP entry | cache ARP / entrée ARP | |
| gateway / default gateway | passerelle (par défaut) | |
| router-on-a-stick | routeur en sous-interfaces 802.1Q | |
| SVI (switched virtual interface) | interface VLAN (SVI) | |
| routed port | port routé | `no switchport` |
| process switching / fast switching / CEF | commutation par processus / rapide / CEF | |
| FIB / adjacency table | FIB / table d'adjacences | |
| TCAM | TCAM | mémoire ternaire |
| glean adjacency | adjacence « glean » | ARP manquant : le paquet remonte au CPU |
| SDM template | modèle SDM | répartition TCAM |
| root bridge / root port / designated port | pont racine / port racine / port désigné | |
| alternate / backup port (RSTP) | port alternatif / de secours | |
| blocking / listening / learning / forwarding | bloqué / écoute / apprentissage / transmission | états 802.1D |
| discarding (RSTP) | rejet (discarding) | |
| bridge priority / system ID extension | priorité de pont / extension d'ID système | priorité + VLAN |
| path cost | coût de chemin | short (16 bits) ou long (32 bits) |
| topology change notification (TCN) | notification de changement de topologie | |
| edge port / PortFast | port de bordure / PortFast | |
| point-to-point / shared link type | type de lien point à point / partagé | duplex |
| proposal / agreement | proposition / accord | synchronisation RSTP |
| Root Guard / BPDU Guard / Loop Guard / BPDU Filter | gardes (root, BPDU, boucle) / filtre BPDU | ne se traduisent pas dans les commandes |
| err-disabled | err-disabled | état d'un port désactivé par erreur |
| unidirectional link | lien unidirectionnel | UDLD |
| MST region / instance / IST / CIST | région / instance MST / IST / CIST | |
| region boundary | frontière de région | |
| PVST simulation | simulation PVST | interop MST ↔ PVST+ |
| pruning (VTP / manual) | élagage | ⚠️ « trunk link pruning » = VLAN retiré du trunk |
| VTP server / client / transparent / off | serveur / client / transparent / désactivé | |
| configuration revision number | numéro de révision | la « bombe VTP » |
| DTP (dynamic desirable / auto / nonegotiate) | négociation de trunk | |
| EtherChannel / port channel / bundle | agrégat de liens (EtherChannel) | |
| member interface | interface membre | |
| LACP active / passive · PAgP desirable / auto | modes LACP / PAgP | |
| load balancing hash | répartition de charge (hachage) | |
| suspended (member) | membre suspendu | flag `s` |

## Partie III — Routage

| Anglais | Français | Remarque |
|---|---|---|
| routing table (RIB) | table de routage (RIB) | |
| prefix length / longest match | longueur de préfixe / plus long préfixe | |
| administrative distance (AD) | distance administrative | ⚠️ « distance » seule dans les énoncés |
| metric | métrique | |
| equal-cost multipath (ECMP) | partage de charge à coût égal | |
| unequal-cost load balancing | partage de charge à coût inégal | EIGRP `variance` |
| directly attached / recursive / fully specified static route | statique directement attachée / récursive / complète | |
| floating static route | statique flottante | AD élevée |
| null route / discard route | route vers Null0 | |
| policy-based routing (PBR) | routage par politique | |
| route map / match / set | route-map / clause match / clause set | |
| VRF (virtual routing and forwarding) | VRF (instance de routage virtuelle) | |
| route leaking | fuite de routes entre VRF | |
| distance vector / link state / path vector | vecteur de distance / état de liens / vecteur de chemin | |
| split horizon / poison reverse | horizon partagé / empoisonnement inverse | |
| hold-down timer | temporisateur de maintien | |
| neighbor / adjacency / peer | voisin / adjacence / pair (BGP) | |
| hello / dead (hold) interval | intervalle hello / dead (hold) | |
| successor / feasible successor | successeur / successeur faisable | EIGRP |
| feasible distance (FD) / reported distance (RD) | distance faisable / distance rapportée | |
| feasibility condition | condition de faisabilité | RD < FD |
| active / passive route (DUAL) | route active / passive | ⚠️ « active » = en recherche (mauvais signe) |
| query / reply / stuck in active (SIA) | requête / réponse / bloqué en actif | |
| wide metrics / classic metrics | métriques larges / classiques | |
| K values | valeurs K | |
| named mode / classic mode (EIGRP) | mode nommé / classique | |
| summarization / summary route | résumé / route résumée | ⚠️ pas « agrégation » (BGP) |
| router ID (RID) | identifiant de routeur | |
| designated router (DR) / backup DR (BDR) / DROTHER | DR / BDR / DROTHER | |
| area / backbone area / ABR / ASBR | zone / zone fédératrice (area 0) / routeur de bordure de zone / de système autonome | |
| intra-area / inter-area / external route | route intra-zone / inter-zone / externe | O, O IA, O E1/E2 |
| LSA (link-state advertisement) | annonce d'état de lien | |
| LSDB | base de données d'états de liens | |
| flooding / sequence number / age | inondation / numéro de séquence / âge | |
| discontiguous area | zone discontiguë | |
| passive interface | interface passive | |
| network type (broadcast, point-to-point, loopback) | type de réseau | |
| reference bandwidth | bande passante de référence | `auto-cost` |
| default route advertisement | annonce de route par défaut | `default-information originate` |
| area range / summary-address | résumé inter-zones / externe | |
| filtering / distribute list / prefix list | filtrage / liste de distribution / liste de préfixes | |
| link-local address | adresse de lien local | FE80::/10, next-hop OSPFv3 |
| address family (AF) | famille d'adresses | |
| autonomous system (AS) / ASN | système autonome / numéro d'AS | |
| eBGP / iBGP / multihop | BGP externe / interne / à sauts multiples | |
| path attribute (well-known mandatory…) | attribut de chemin | |
| next hop / next-hop-self | prochain saut | |
| AS_PATH / prepending | chemin d'AS / allongement | |
| local preference / weight / MED / origin | préférence locale / poids / discriminateur multi-sortie / origine | |
| best path selection | sélection du meilleur chemin | |
| aggregate / atomic aggregate / AS_SET | agrégat / agrégat atomique / ensemble d'AS | |
| route refresh / soft reconfiguration | rafraîchissement de routes / reconfiguration douce | `clear ip bgp * soft` |
| transit AS / multihoming | AS de transit / multi-raccordement | |
| community (NO_EXPORT, NO_ADVERTISE…) | communauté | |
| regular expression | expression régulière | AS_PATH ACL |
| multicast group / source / receiver | groupe / source / récepteur multicast | |
| IGMP membership report / leave / query / querier | rapport d'appartenance / départ / requête / interrogateur | |
| IGMP snooping | écoute IGMP | |
| PIM dense / sparse mode | PIM mode dense / épars | |
| shared tree (RPT) / source tree (SPT) | arbre partagé / arbre de source | (*,G) / (S,G) |
| rendezvous point (RP) | point de rendez-vous | |
| reverse path forwarding (RPF) | transmission par chemin inverse | |
| prune / graft / assert / join | élagage / greffe / assertion / adhésion | |
| SPT switchover | bascule vers l'arbre de source | |
| designated router (PIM) / forwarder | DR PIM / transmetteur (assert) | |
| Auto-RP / BSR / mapping agent / candidate RP | Auto-RP / routeur d'amorçage / agent de correspondance / RP candidat | |
| SSM / bidir / MSDP / anycast RP | SSM / PIM bidirectionnel / MSDP / RP anycast | v1.2 |

## Partie IV-V — Services et overlay

| Anglais | Français | Remarque |
|---|---|---|
| bandwidth / latency / jitter / packet loss | bande passante / latence / gigue / perte de paquets | |
| serialization / propagation / processing delay | délai de sérialisation / de propagation / de traitement | |
| best effort / IntServ / DiffServ | meilleur effort / services intégrés / différenciés | |
| classification / marking | classification / marquage | |
| trust boundary | frontière de confiance | |
| CoS (PCP) / DSCP / IP precedence / ToS | classe de service / DSCP / précédence IP | |
| per-hop behavior (PHB) : CS, DF, AF, EF | comportement par saut | |
| policing / shaping / markdown | limitation / lissage / abaissement de marquage | ⚠️ policer **jette**, shaper **retarde** |
| token bucket / Bc / Be / CIR / PIR | seau à jetons / rafale engagée / excédentaire / débit engagé / de pointe | |
| single-rate / two-rate three-color | à un débit / deux débits, trois couleurs | srTCM / trTCM |
| congestion management / avoidance | gestion / évitement de congestion | |
| queuing : FIFO, CBWFQ, LLQ, priority queue | files d'attente | |
| tail drop / WRED | rejet en fin de file / rejet anticipé pondéré | |
| stratum / NTP server / peer / client | strate / serveur / pair / client NTP | |
| grandmaster / boundary / transparent clock (PTP) | horloge grand-maître / de frontière / transparente | |
| first-hop redundancy protocol (FHRP) | protocole de redondance de premier saut | HSRP, VRRP, GLBP |
| virtual IP / virtual MAC | adresse IP / MAC virtuelle | |
| active / standby · master / backup · AVG / AVF | actif / en attente · maître / secours · passerelle / transmetteur virtuel actif | |
| preemption | préemption | |
| object tracking | suivi d'objet | |
| inside local / inside global / outside local / outside global | adresses NAT (locale/globale, interne/externe) | ⚠️ apprendre le tableau par cœur |
| static / dynamic (pooled) NAT / PAT (overload) | NAT statique / dynamique / PAT (surcharge) | |
| overlay / underlay | réseau superposé / sous-jacent | |
| tunnel source / destination / mode | source / destination / mode du tunnel | |
| recursive routing | routage récursif | le tunnel apprend sa propre destination |
| transport mode / tunnel mode (IPsec) | mode transport / tunnel | |
| transform set / IKE / SA / crypto map / IPsec profile / VTI | jeu de transformation / IKE / association de sécurité / crypto map / profil IPsec / interface tunnel virtuelle | |
| authentication header (AH) / ESP | en-tête d'authentification / charge utile de sécurité encapsulée | |
| site-to-site / remote access VPN | VPN site à site / d'accès distant | |
| EID / RLOC / ITR / ETR / map server / map resolver (LISP) | identifiant / localisateur / routeurs d'entrée/sortie / serveur / résolveur de correspondance | |
| VTEP / VNI / VXLAN header | point de terminaison / identifiant de réseau virtuel / en-tête VXLAN | UDP 4789 |

## Parties VII-IX — Architecture, assurance, sécurité, SDN

| Anglais | Français | Remarque |
|---|---|---|
| access / distribution / core layer | couche d'accès / de distribution / de cœur | |
| two-tier (collapsed core) / three-tier | deux niveaux (cœur replié) / trois niveaux | |
| routed access | accès routé | L3 jusqu'à l'accès |
| SSO / NSF / graceful restart (GR) / NSR | commutation avec état / transmission sans interruption / redémarrage gracieux / routage sans interruption | |
| StackWise / VSS / StackWise Virtual | empilage / système virtuel | « simplified campus » |
| fabric / edge node / border node / control plane node | fabrique / nœud de bordure d'accès / de bordure / de plan de contrôle | SD-Access |
| virtual network (VN) / scalable group tag (SGT) | réseau virtuel / étiquette de groupe | |
| anycast gateway | passerelle anycast | |
| vBond / vManage / vSmart / vEdge · Validator / Manager / Controller / Edge | contrôleurs SD-WAN (anciens / nouveaux noms) | v1.2 : « Catalyst SD-WAN » |
| OMP / TLOC / application-aware routing | protocole de gestion d'overlay / localisateur de transport / routage sensible aux applications | |
| ping / traceroute (extended) | ping / traceroute (étendu) | |
| conditional debugging | débogage conditionnel | `debug condition` |
| SNMP manager / agent / MIB / OID / trap / inform | gestionnaire / agent / base d'informations / identifiant d'objet / interruption / notification confirmée | |
| syslog severity / facility | sévérité / origine syslog | 0 emergencies … 7 debugging |
| NetFlow / Flexible NetFlow : flow record / exporter / monitor | enregistrement / exportateur / moniteur de flux | |
| SPAN / RSPAN / ERSPAN : source / destination session | session de miroir (locale / distante / encapsulée) | |
| IP SLA : probe / operation / responder | sonde / opération / répondeur | |
| threat defense / endpoint security | défense contre les menaces / sécurité des terminaux | |
| next-generation firewall (NGFW) / IPS | pare-feu / système de prévention d'intrusion de nouvelle génération | |
| supplicant / authenticator / authentication server | demandeur / authentificateur / serveur d'authentification | 802.1X |
| MAC authentication bypass (MAB) | authentification par adresse MAC | |
| web authentication (local / central) | authentification web (locale / centrale) | |
| change of authorization (CoA) | changement d'autorisation | |
| TrustSec : classification / propagation / enforcement | classification / propagation / application | SGT, SXP, SGACL |
| MACsec (downlink / uplink) | chiffrement MACsec (vers hôte / entre switchs) | 802.1AE |
| access control list (standard / extended / named) | liste de contrôle d'accès | |
| PACL / VACL / RACL | ACL de port / de VLAN / routée | |
| line (console, vty, aux) / transport input | ligne / protocoles d'accès entrants | |
| privilege level / role-based access control (RBAC) | niveau de privilège / contrôle d'accès par rôle | |
| exec-timeout / absolute-timeout | délai d'inactivité / délai absolu | |
| AAA : authentication / authorization / accounting | authentification / autorisation / traçabilité | TACACS+, RADIUS |
| zone-based firewall : zone / zone pair / self zone | pare-feu par zones / paire de zones / zone self | |
| control plane policing (CoPP) | limitation du plan de contrôle | |
| hardening | durcissement | |
| hypervisor (type 1 / type 2) / virtual machine / container | hyperviseur (natif / hébergé) / machine virtuelle / conteneur | |
| virtual switch (vSwitch, OVS) | commutateur virtuel | |
| NFV / VNF / VIM / MANO | virtualisation des fonctions réseau / fonction réseau virtuelle / gestionnaire d'infrastructure virtualisée / gestion et orchestration | |
| PCI passthrough / SR-IOV / DPDK | passage direct PCI / virtualisation d'E/S à racine unique / kit de développement du plan de données | |
| northbound / southbound API | API nord / sud | |
| REST / CRUD / HTTP verbs (GET, POST, PUT, PATCH, DELETE) | REST / créer-lire-modifier-supprimer / verbes HTTP | |
| status code (2xx, 4xx, 5xx) | code de réponse | ⚠️ 401 vs 403 vs 404 |
| payload / header / token / rate limiting | charge utile / en-tête / jeton / limitation de débit | sécurité des API (v1.2) |
| data model / YANG / NETCONF / RESTCONF / datastore (running, candidate) | modèle de données / YANG / … / base de configuration | |
| JSON / XML / YAML | formats de données | |
| EEM applet / event / action | applet EEM / événement / action | |
| agent-based / agentless | avec agent / sans agent | Puppet, Chef, Salt vs Ansible |
| playbook / inventory / module / idempotent | livre de jeu / inventaire / module / idempotent | Ansible |
| intent-based networking / closed loop | réseau fondé sur l'intention / boucle fermée | Catalyst Center |

## Formulations typiques des énoncés

| L'énoncé dit… | Il faut comprendre… |
|---|---|
| *Which statement is true / accurate?* | une seule proposition est exacte ; les autres contiennent une erreur précise |
| *Which two… (Choose two.)* | exactement deux ; le moteur `quiz.py` l'indique de la même façon |
| *Refer to the exhibit.* | lire la sortie **avant** les choix ; la réponse y est |
| *Drag and drop… from the left onto the right* | associer termes et définitions : les flashcards s'y préparent |
| *What is the first/next step?* | ordre d'un processus (adjacence, élection, algorithme de sélection) |
| *…with the least administrative effort* | la solution la plus courte qui respecte toutes les contraintes |
| *…without affecting other traffic / users* | éliminer les réponses à effet de bord (shutdown, clear process…) |
| *By default…* | valeur d'usine : timers, priorités, AD, références |
