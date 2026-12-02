# Chapitre 27 — Virtualization

| | |
|---|---|
| 📖 **Livre** | Chapitre 27 « Virtualization » (p. 826-849) |
| 🎯 **Blueprint ENCOR v1.2** | 2.1 « Describe device virtualization technologies : hypervisor type 1 and 2, virtual machine, virtual switching » |
| 🏷️ **Tags** | 🎯 hyperviseurs, VM, conteneurs, commutation virtuelle · 📘 NFV, performances des VNF, ENFV |
| ⏱️ **Durée** | Lecture ≈ 2 h · Labs ≈ 3 h · Lab examen 25 min |
| 🖥️ **Ressources** | aucun lab EVE-NG : ton **Proxmox**, ta **VM EVE-NG** et la **toolbox** sont le terrain du lab · [`inventaire.py`](inventaire.py) · [`ovs-lab.sh`](ovs-lab.sh) |
| ✅ **Prérequis** | Chapitre 1 (commutation), 5 (VLAN, trunks) · [00-setup/01](../../00-setup/01-proxmox-eve-ng.md) |

> Ton installation est elle-même un cas d'école : un hyperviseur de type 1 (Proxmox, KVM), une VM EVE-NG qui fait tourner d'autres VM (virtualisation imbriquée) et des processus IOL qui se comportent presque comme des conteneurs. Le lab consiste à l'observer, puis à monter sur la toolbox des conteneurs et un Open vSwitch avec VLAN.

---

## Sommaire

1. [Objectifs](#1-objectifs) · 2. [Correspondance livre ↔ workbook](#2-correspondance-livre--workbook) · 3. [Le terrain](#3-le-terrain) · 4. [Concepts en schémas](#4-les-concepts-en-schémas) · 5. [Niveau 1](#5-lab-niveau-1--guidé) · 6. [Niveau 2](#6-lab-niveau-2--autonome) · 7. [Niveau 3](#7-niveau-3--défis) · 8. [Wireshark](#8-wireshark) · 9. [Exercices papier](#9-exercices-papier) · 10. [Tickets](#10-tickets-de-dépannage) · 11. [Validation](#11-validation) · 12. [Auto-évaluation](#12-auto-évaluation) · 13. [Pour aller plus loin](#13-pour-aller-plus-loin) · 14. [⏱️ Lab examen](#14-️-lab-chronométré--format-examen)

Fichiers associés : [`cheatsheet.md`](cheatsheet.md) · [`flashcards.csv`](flashcards.csv) · [`quiz.yaml`](quiz.yaml) (QCM, 20 questions) · [`inventaire.py`](inventaire.py) · [`ovs-lab.sh`](ovs-lab.sh)

---

## 1. Objectifs

- Distinguer hyperviseurs de type 1 et de type 2, machines virtuelles et conteneurs.
- Décrire la commutation virtuelle (OVS, vSphere VSS et VDS, Hyper-V, libvirt) et la monter avec Open vSwitch.
- Décrire l'architecture NFV de l'ETSI (NFVI, VNF, VIM, EM, MANO, OSS/BSS) et ses avantages.
- Expliquer les goulets d'étranglement d'E/S des VNF et les solutions OVS-DPDK, PCI passthrough, SR-IOV.
- Décrire Cisco Enterprise NFV (NFVIS, ENCS, Catalyst Center comme MANO).

## 2. Correspondance livre ↔ workbook

| Section du livre | Page | Où la pratiquer |
|---|---|---|
| Server Virtualization : Virtual Machines | 828-830 | §4.1 · Lab 1.1, 1.2 · Ex. E1 |
| Containers | 830-831 | §4.1 · Lab 2.1 · Ex. E2 |
| Virtual Switching | 831-833 | §4.2 · Lab 1.3, 2.2 · Tickets T1-T4 |
| Network Functions Virtualization : NFVI, VNF, VIM, EM, MANO, OSS/BSS | 833-836 | §4.3 · Ex. E3, E4 |
| VNF Performance (E/S, interruptions, DMA, espace noyau / utilisateur) | 836-839 | §4.4 · Ex. E5 |
| OVS-DPDK · PCI Passthrough · SR-IOV | 839-842 | §4.4 · Lab 1.1 · Défi D1 · Ex. E6 |
| Cisco ENFV · ENFV Solution Architecture | 842-847 | §4.5 · Défi D3 · Ex. E7 |

## 3. Le terrain

| Machine | Ce qu'elle illustre |
|---|---|
| Hôte Proxmox (Xeon E-2378G, 128 Go) | hyperviseur de **type 1** (KVM dans le noyau Linux), VM, ponts `vmbr` |
| VM EVE-NG | **virtualisation imbriquée** : QEMU/KVM dans une VM ; IOL = simples processus ; ponts Linux entre nœuds |
| Toolbox (VM Ubuntu) | conteneurs Docker, Open vSwitch, espaces de noms réseau |

```bash
# sur la toolbox
sudo apt install docker.io openvswitch-switch
sudo usermod -aG docker $USER      # puis reconnecte-toi
```

## 4. Les concepts en schémas

### 4.1 Machines virtuelles et conteneurs

```mermaid
flowchart TB
    subgraph T1 ["Type 1 (bare metal)"]
      direction TB
      HW1["Matériel"] --> HV1["Hyperviseur<br/>(ESXi, KVM/Proxmox, Hyper-V)"] --> VM1["VM : OS invité + appli"]
    end
    subgraph T2 ["Type 2 (hébergé)"]
      direction TB
      HW2["Matériel"] --> OS2["OS hôte"] --> HV2["Hyperviseur<br/>(VMware Workstation, Fusion, VirtualBox)"] --> VM2["VM"]
    end
    subgraph CT ["Conteneurs"]
      direction TB
      HW3["Matériel"] --> OS3["OS hôte (noyau partagé)"] --> RT["Moteur (Docker, LXD…)"] --> C["Conteneur : appli + bibliothèques"]
    end
```

| | VM | Conteneur |
|---|---|---|
| Isolation | OS complet par VM | noyau partagé, espaces de noms et cgroups |
| Taille, démarrage | Go, minutes | Mo, secondes |
| OS différents | oui | même noyau que l'hôte |
| Exemples | c8000v, ISE, vWLC | Docker, rkt, LXD, conteneurs Windows, OCI |

### 4.2 La commutation virtuelle

```mermaid
flowchart LR
    VM1["VM / conteneur A<br/>(vNIC)"] --> VS["Commutateur virtuel<br/>(OVS, vSphere VSS/VDS,<br/>Hyper-V, libvirt)"]
    VM2["VM / conteneur B"] --> VS
    VS --> PNIC["Carte physique (uplink)"] --> SW["Switch physique"]
```

Un commutateur virtuel apprend les MAC, sépare les VLAN et peut faire des trunks, comme un switch physique. Le **VDS** de VMware centralise la configuration pour tout un cluster et suit les VM lors des migrations à chaud.

### 4.3 L'architecture NFV de l'ETSI

| Bloc | Rôle | Exemples |
|---|---|---|
| NFVI | ressources de calcul, stockage, réseau (physiques et virtuelles) | serveurs x86, hyperviseur |
| VNF | fonction réseau logicielle | c8000v, ASAv, FTDv, vWLC |
| VIM | gère l'NFVI | OpenStack, VMware vCenter |
| EM | configure et supervise une VNF | gestionnaire du fournisseur |
| MANO | orchestre le cycle de vie des VNF et des services | NFVO, VNFM |
| OSS/BSS | systèmes de l'opérateur (exploitation, facturation) | — |

Avantages : moins de capex et d'opex, mise sur le marché plus rapide, élasticité, ouverture aux fournisseurs logiciels.

### 4.4 Les performances d'E/S

```mermaid
flowchart LR
    subgraph STD ["vSwitch classique"]
      A1["VNF"] --> K["noyau : vSwitch<br/>(interruptions, copies)"] --> N1["NIC"]
    end
    subgraph DPDK ["OVS-DPDK"]
      A2["VNF"] --> U["vSwitch en espace utilisateur<br/>(polling, pas d'interruptions)"] --> N2["NIC"]
    end
    subgraph PT ["PCI passthrough"]
      A3["VNF"] ==>|"accès direct, exclusif"| N3["NIC entière"]
    end
    subgraph SR ["SR-IOV"]
      A4["VNF 1"] ==> VF1["VF"]
      A5["VNF 2"] ==> VF2["VF"]
      VF1 & VF2 --> PF["NIC (PF)"]
    end
```

| Technique | Avantage | Limite |
|---|---|---|
| OVS-DPDK | vSwitch rapide, toujours flexible | consomme des cœurs (polling) et des hugepages |
| PCI passthrough | performance proche du matériel | une carte par VM, pas de migration à chaud |
| SR-IOV | une carte découpée en *Virtual Functions* partagées | dépend de la carte ; trafic entre VF : VEB (dans la carte) ou VEPA (renvoyé au switch) |

### 4.5 Cisco Enterprise NFV

| Couche | Composant |
|---|---|
| MANO | Catalyst Center (anciennement DNA Center) : conception et déploiement des VNF en agence |
| VNF | Catalyst 8000V, ASAv, FTDv, vWAAS, 9800-CL, ThousandEyes, Meraki vMX, tiers (F5, Check Point…) |
| NFVIS | Linux + KVM + vSwitch + API, avec Zero Touch Provisioning |
| Matériel | ENCS 5400, Catalyst 8200 uCPE, serveurs UCS |

## 5. Lab niveau 1 — guidé

### Lab 1.1 — Inventaire des trois machines (📖 Virtual Machines)

Copie [`inventaire.py`](inventaire.py) sur l'hôte Proxmox, la VM EVE-NG et la toolbox, puis lance `python3 inventaire.py` (avec `sudo` pour tout voir). Compare :

| Question | Proxmox | EVE-NG | toolbox |
|---|---|---|---|
| Virtualisation détectée (`systemd-detect-virt`) | | | |
| Extensions VT-x visibles ? KVM disponible ? | | | |
| Virtualisation imbriquée activée ? | | | |
| Ponts Linux, OVS ? | | | |
| IOMMU active ? cartes SR-IOV ? hugepages ? | | | |

Pourquoi EVE-NG voit-il VT-x, alors qu'il est lui-même une VM ? (Indice : le type de CPU de la VM dans Proxmox, `qm config <id>`.)

### Lab 1.2 — L'hyperviseur Proxmox (📖 Type 1)

Sur l'hôte Proxmox : `qm list`, `qm config <id de la VM EVE-NG>`, `cat /proc/cpuinfo | grep -c vmx`. Repère le type de CPU, le nombre de cœurs, la RAM, le pont réseau (`net0: … bridge=vmbr0`). Proxmox est-il de type 1 ou 2 ? Justifie.

### Lab 1.3 — Les nœuds d'EVE-NG (📖 Virtual Switching)

Démarre un lab qui mélange IOL et QEMU (le chapitre 24, par exemple), puis sur la VM EVE-NG :

```bash
ps -eo pid,rss,args --sort=-rss | grep -E 'qemu|iol' | head
ip -br link show type bridge | head
bridge link | head
```

Quelle mémoire consomme un IOL par rapport à un c8000v ? Qu'est-ce qui relie deux nœuds dans EVE-NG ?

## 6. Lab niveau 2 — autonome

### Lab 2.1 — Des conteneurs (📖 Containers)

Sur la toolbox :

```bash
docker run -d --name web1 -p 8080:80 nginx
docker run --rm alpine ip addr
docker stats --no-stream
docker image ls
```

Combien de Mo pour l'image nginx et pour le conteneur en marche ? Compare avec la VM EVE-NG. Le conteneur `alpine` voit-il le noyau de la toolbox (`docker run --rm alpine uname -r`) ?

### Lab 2.2 — Open vSwitch avec VLAN (📖 Virtual Switching)

```bash
cd part09-sdn/ch27-virtualization
sudo ./ovs-lab.sh up
sudo ovs-vsctl show
sudo ip netns exec h1 ping -c2 172.16.10.12      # même VLAN
sudo ip netns exec h1 ping -c2 172.16.20.11      # VLAN différent, via r1
sudo ovs-appctl fdb/show br-lab                   # table MAC
```

Le lab crée un bridge OVS, trois « hôtes » (espaces de noms réseau) en VLAN 10 et 20, et un routeur `r1` relié par un **trunk** avec deux sous-interfaces : un *router on a stick* entièrement logiciel. Retrouve dans `ovs-vsctl show` les ports d'accès (`tag`) et le trunk (`trunks`).

## 7. Niveau 3 — défis

**D1 — Prêt pour SR-IOV ?** D'après l'inventaire de ton hôte Proxmox : IOMMU active ? Carte SR-IOV ? Que faudrait-il activer dans le BIOS et sur la ligne de commande du noyau (`intel_iommu=on`) pour donner une carte en PCI passthrough à une VM ?

**D2 — SPAN virtuel.** Dans le lab OVS, copie le trafic du port `h1-p` vers un nouveau port interne `mon0` (`ovs-vsctl -- --id=@p get port h1-p -- --id=@m create mirror …`) et observe-le avec `tcpdump -i mon0`.

**D3 — Ton infrastructure en vocabulaire NFV.** Associe à chaque bloc ETSI un élément de ton installation : NFVI, VNF, VIM, MANO.

<details>
<summary>✅ Pistes</summary>

- **D1** : VT-d activé dans le BIOS, `intel_iommu=on iommu=pt` dans la ligne du noyau Proxmox, modules `vfio`, puis `hostpci0` dans la configuration de la VM. SR-IOV exige une carte qui le supporte (Intel X710, E810…).
- **D2** : `ovs-vsctl add-port br-lab mon0 -- set interface mon0 type=internal`, puis `ovs-vsctl -- --id=@p get port h1-p -- --id=@m get port mon0 -- --id=@r create mirror name=m0 select-src-port=@p select-dst-port=@p output-port=@m -- set bridge br-lab mirrors=@r`, `ip link set mon0 up`.
- **D3** : NFVI = Proxmox et ton serveur ; VNF = c8000v, ASAv, vWLC ; VIM = Proxmox (et EVE-NG pour les nœuds) ; MANO = toi et `lab.py` (orchestration des labs).
</details>

## 8. Wireshark

Les captures se font avec `tcpdump` (`-w fichier.pcap` pour les ouvrir ensuite dans Wireshark sur ton poste).

| # | Point de capture | Filtre d'affichage | Action | Ce qu'il faut trouver |
|---|---|---|---|---|
| W1 | `sudo ip netns exec r1 tcpdump -eni r1-eth0 -w w1.pcap` | `vlan && icmp` ; colonne `vlan.id` | `ip netns exec h1 ping -c2 172.16.20.11` | la même requête ICMP **deux fois** : `vlan.id == 10` à l'arrivée sur r1, `vlan.id == 20` après routage ; MAC source = r1 dans la seconde |
| W2 | `sudo tcpdump -eni h1-p -w w2.pcap` (côté OVS) | `!vlan && icmp` | même ping | aucune en-tête 802.1Q : le port d'accès (`tag: 10`) retire l'étiquette en sortie et l'ajoute en entrée |
| W3 | `sudo tcpdump -eni h1-p -w w3.pcap` | `arp` | `ip -n h1 neigh flush all` puis ping | ARP who-has 172.16.10.254 → is-at (MAC de r1-eth0.10) ; la MAC apparaît ensuite dans `ovs-appctl fdb/show` au port du trunk |
| W4 | sur la VM EVE-NG : `tcpdump -eni vnet0_1 -w w4.pcap` (pont d'un lien) | `ospf` ou `cdp` | lab du chap. 8 démarré | le même trafic que la capture de l'interface web d'EVE-NG : chaque lien EVE est un pont Linux auquel on peut s'attacher |
| W5 | toolbox : `sudo tcpdump -eni mon0 -w w5.pcap` (après le défi D2) | `ip.addr == 172.16.10.11` | trafic de h1 | copie intégrale du port `h1-p` : un SPAN logiciel (miroir OVS) |

> **Procédure.** Pour voir la colonne VLAN : *Édition → Préférences → Colonnes*, ajoute un champ personnalisé `vlan.id`. Pour copier les pcap vers ton poste : `scp toolbox:~/w1.pcap .`.

## 9. Exercices papier

**E1 — Hyperviseurs.** Type 1 ou 2 : ESXi, VirtualBox, Proxmox (KVM), VMware Fusion, Hyper-V Server ?

**E2 — VM ou conteneur ?** a) faire tourner un c8000v ; b) déployer 50 copies d'un microservice ; c) un service Windows sur un hôte Linux.

**E3 — ETSI.** Qui gère les ressources de l'NFVI ? Qui orchestre le cycle de vie des VNF ?

**E4 — Avantages.** Trois avantages de NFV cités par le livre.

**E5 — E/S.** Pourquoi une VNF qui reçoit beaucoup de petits paquets sature-t-elle le CPU avec un vSwitch noyau classique ?

**E6 — Choisir.** Un pare-feu virtuel doit atteindre le débit de la carte et ne jamais migrer ; dix VNF doivent partager une carte 25 Gb/s avec de bonnes performances : quelles techniques ?

**E7 — ENFV.** Quel composant joue le rôle de MANO dans Cisco ENFV ? Qu'est-ce que NFVIS ?

<details>
<summary>✅ Corrigés</summary>

- **E1** : type 1 : ESXi, Proxmox (KVM), Hyper-V Server ; type 2 : VirtualBox, VMware Fusion.
- **E2** : a) VM (il lui faut son propre noyau IOS XE) ; b) conteneurs ; c) VM (noyau différent).
- **E3** : le VIM ; le MANO (NFVO et VNFM).
- **E4** : moins de capex et d'opex, mise en service plus rapide, élasticité (et retour sur investissement, ouverture aux fournisseurs logiciels, tests à moindre risque).
- **E5** : chaque paquet provoque interruptions, copies entre espace noyau et utilisateur et changements de contexte.
- **E6** : PCI passthrough ; SR-IOV (une VF par VNF).
- **E7** : Catalyst Center ; le système d'exploitation de l'hôte (Linux, KVM, vSwitch, API, ZTP) qui héberge les VNF sur ENCS ou un uCPE.
</details>

## 10. Tickets de dépannage

État de départ : `sudo ./ovs-lab.sh up` et `check` à 5/5.

```bash
sudo ./ovs-lab.sh break T1
sudo ./ovs-lab.sh check
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « h2 ne joint plus ni h1 ni sa passerelle ; h1 et h3 vont bien. » | ⭐ |
| **T2** | « Le VLAN 20 est isolé : h3 ne joint plus sa passerelle. » | ⭐⭐ |
| **T3** | « Chaque hôte joint sa passerelle, mais plus rien ne passe d'un VLAN à l'autre. » | ⭐⭐ |
| **T4** | « h1 joint h2 et sa passerelle, mais pas h3. h2 joint h3. » | ⭐⭐⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : le port `h2-p` est passé dans le VLAN 20. Correction : `sudo ovs-vsctl set port h2-p tag=10`.
- **T2** : le trunk de r1 ne transporte plus que le VLAN 10. Correction : `sudo ovs-vsctl set port r1-p trunks=10,20`.
- **T3** : le routage est désactivé dans r1. Correction : `sudo ip netns exec r1 sysctl -w net.ipv4.ip_forward=1`.
- **T4** : h1 a un masque /16 : il croit h3 sur son réseau et l'ARP sans réponse, au lieu de passer par sa passerelle. Correction : remettre 172.16.10.11/24 (relancer `sudo ./ovs-lab.sh up` le fait aussi).
</details>

## 11. Validation

```bash
python3 inventaire.py                 # sur les trois machines : tableau du Lab 1.1 rempli
sudo ./ovs-lab.sh check               # 5/5
sudo ./ovs-lab.sh exam                # lab chronométré (§14) : 10/10
```

## 12. Auto-évaluation

> QCM format examen : `python3 scripts/quiz.py --chapitre 27` (20 questions, corrigé immédiat ; `--examen` pour le chrono).

1. Différence entre hyperviseur de type 1 et de type 2 ?
2. Qu'apporte un conteneur par rapport à une VM, et que perd-il ?
3. Qu'est-ce qu'un commutateur virtuel ? Citer trois produits.
4. Avantage du vSphere Distributed Switch ?
5. Les blocs de l'architecture NFV de l'ETSI ?
6. Pourquoi les performances d'E/S sont-elles un problème pour les VNF ?
7. OVS-DPDK, PCI passthrough, SR-IOV : principe et limite de chacun ?
8. VEB ou VEPA ?
9. Les couches de Cisco ENFV ?

<details>
<summary>✅ Réponses</summary>

1. Type 1 : directement sur le matériel. Type 2 : application sur un OS hôte.
2. Légèreté, densité, démarrage en secondes ; mais noyau partagé avec l'hôte (même famille d'OS, isolation moindre).
3. Un switch logiciel entre les vNIC des VM et les cartes physiques : OVS, vSphere VSS / VDS, Hyper-V Virtual Switch, libvirt.
4. Configuration centralisée pour tous les hôtes d'un cluster, cohérente, et qui suit les VM en migration.
5. NFVI, VNF, VIM, EM, MANO, OSS/BSS.
6. Interruptions, copies et changements de contexte pour chaque paquet consomment le CPU.
7. OVS-DPDK : vSwitch en espace utilisateur avec polling (coûte des cœurs). PCI passthrough : carte donnée à une seule VM (pas de partage ni de migration). SR-IOV : carte découpée en VF (selon le matériel).
8. VEB : la carte commute elle-même le trafic entre VF. VEPA : elle l'envoie au switch externe, qui le renvoie.
9. MANO (Catalyst Center), VNF, NFVIS, matériel (ENCS, uCPE, UCS).
</details>

**Checklist** — je sais :

- [ ] situer mon installation (Proxmox, EVE-NG, toolbox) dans les types d'hyperviseurs ;
- [ ] faire tourner et mesurer des conteneurs ;
- [ ] construire et dépanner un Open vSwitch avec VLAN et trunk ;
- [ ] expliquer l'architecture NFV et les techniques d'accélération d'E/S ;
- [ ] décrire Cisco ENFV.

## 13. Pour aller plus loin

- ⬅️ [Chapitre 26 — Device Access Control and Infrastructure Security](../../part08-security/ch26-device-security/README.md)
- 📚 [Partie IX — vue d'ensemble](../README.md)
- ➡️ [Chapitre 28 — Foundational Network Programmability Concepts](../ch28-programmability/README.md)

## 14. ⏱️ Lab chronométré — format examen

> Chronomètre : **25 minutes**, sur la toolbox (`sudo ./ovs-lab.sh up` comme état de départ). Ce chapitre est surtout conceptuel à l'examen (item 1.1) : le lab sert à ancrer vSwitch, VLAN, isolation et plan de données programmable. Vérification : `sudo ./ovs-lab.sh exam`.

**Contexte.** NetCorp ajoute un VLAN 30 (IoT) à son infrastructure virtualisée et veut l'isoler du VLAN 20, tout en gardant la supervision du port de h1 et en raccordant un conteneur au VLAN 10.

**Exigences**

1. Crée un hôte `h4` (espace de noms, veth `h4-eth0`/`h4-p`) en **VLAN 30**, adresse `172.16.30.11/24`, passerelle `.254`.
2. Étends le trunk vers `r1` au VLAN 30 et ajoute la sous-interface `r1-eth0.30` (`172.16.30.254/24`) : h4 doit joindre h1.
3. Avec une **règle OpenFlow** (pas une ACL dans r1), interdis au VLAN 20 de joindre `172.16.30.0/24` ; h1 (VLAN 10) doit toujours joindre h4.
4. Crée un miroir OVS nommé `m-exam` qui copie le port `h1-p` vers un port interne `mon0` (SPAN logiciel).
5. Lance un conteneur Docker `c1` (`alpine sleep infinity`) et raccorde-le au VLAN 10 d'OVS avec l'adresse `172.16.10.21/24` : h2 doit le pinguer.
6. **Prédictions écrites** : (a) ce que montrera `ovs-appctl fdb/show` pour la MAC de h4 ; (b) pourquoi un `ping h3 → h4` échoue alors que `h4 → h3` échoue aussi (quel sens la règle bloque-t-elle réellement ?) ; (c) dans quel bloc ETSI NFV classer OVS, Docker, Proxmox et r1.

**Contraintes**

- C1 : ne modifie ni `ovs-lab.sh` ni les hôtes h1-h3.
- C2 : les tests du `check` d'origine doivent rester à 5/5.
- C3 : pas d'`iptables` ni de route statique pour l'isolation : uniquement OpenFlow.

**Grille (10 points)** : h4 et VLAN 30 (2) · trunk et routage (2) · règle OpenFlow juste et ciblée (2) · miroir (1) · conteneur raccordé (2) · prédictions (1).

```bash
sudo ./ovs-lab.sh exam
```

<details>
<summary>✅ Corrigé</summary>

```bash
# 1. h4 en VLAN 30
sudo ip netns add h4
sudo ip link add h4-eth0 type veth peer name h4-p
sudo ip link set h4-eth0 netns h4
sudo ovs-vsctl add-port br-lab h4-p tag=30
sudo ip link set h4-p up
sudo ip -n h4 addr add 172.16.30.11/24 dev h4-eth0
sudo ip -n h4 link set h4-eth0 up; sudo ip -n h4 link set lo up
sudo ip -n h4 route add default via 172.16.30.254
# 2. trunk + sous-interface
sudo ovs-vsctl set port r1-p trunks=10,20,30
sudo ip -n r1 link add link r1-eth0 name r1-eth0.30 type vlan id 30
sudo ip -n r1 addr add 172.16.30.254/24 dev r1-eth0.30
sudo ip -n r1 link set r1-eth0.30 up
# 3. règle OpenFlow : VLAN 20 → 172.16.30.0/24 jeté (priorité > NORMAL)
sudo ovs-ofctl add-flow br-lab "priority=100,ip,dl_vlan=20,nw_dst=172.16.30.0/24,actions=drop"
sudo ovs-ofctl add-flow br-lab "priority=100,ip,dl_vlan=30,nw_dst=172.16.20.0/24,actions=drop"
# 4. miroir
sudo ovs-vsctl add-port br-lab mon0 -- set interface mon0 type=internal
sudo ip link set mon0 up
sudo ovs-vsctl -- --id=@p get port h1-p -- --id=@m get port mon0 \
  -- --id=@r create mirror name=m-exam select-src-port=@p select-dst-port=@p output-port=@m \
  -- set bridge br-lab mirrors=@r
# 5. conteneur raccordé à OVS (veth dans l'espace de noms du conteneur)
docker run -d --name c1 --network none alpine sleep infinity
pid=$(docker inspect -f '{{.State.Pid}}' c1)
sudo mkdir -p /var/run/netns && sudo ln -sf /proc/$pid/ns/net /var/run/netns/c1
sudo ip link add c1-eth0 type veth peer name c1-p
sudo ip link set c1-eth0 netns c1
sudo ovs-vsctl add-port br-lab c1-p tag=10
sudo ip link set c1-p up
sudo ip -n c1 addr add 172.16.10.21/24 dev c1-eth0
sudo ip -n c1 link set c1-eth0 up
sudo ip -n c1 route add default via 172.16.10.254
```

- **6a** : la MAC de h4 apparaît avec `VLAN 30` au numéro de port de `h4-p`, et la MAC de r1 apparaît une troisième fois (VLAN 30) sur le port du trunk.
- **6b** : la première règle jette les paquets **étiquetés 20** vers 30 : la requête de h3 est jetée à l'entrée (elle arrive déjà taguée 20 depuis son port d'accès) ; la requête de h4 passe, mais la **réponse** de h3 vers 172.16.30.11 est, elle, jetée : les deux pings échouent avec une seule règle. La seconde règle rend l'isolation symétrique et explicite. Dans OVS, `dl_vlan` teste l'étiquette que porte le paquet **dans le bridge** (ajoutée par le port d'accès), pas la trame telle qu'émise par l'hôte.
- **6c** : NFVI = Proxmox + serveur + OVS/ponts (la couche réseau de l'infrastructure) ; VNF = r1 (routeur logiciel), c8000v, ASAv ; VIM = Proxmox/Docker (gestion des ressources) ; MANO = l'orchestration (toi, `lab.py`, Catalyst Center en production).
- **Pièges** : oublier `ip link set … up` côté OVS ; une règle sans `priority` (0 = égale à NORMAL, ordre indéfini) ; `--network none` indispensable, sinon Docker donne aussi une route par défaut via docker0.
</details>
