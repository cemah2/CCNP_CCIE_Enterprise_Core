# 03 — La VM « toolbox » et les scripts du workbook

La toolbox est une VM Ubuntu 24.04 **hors d'EVE-NG**, directement sur Proxmox. Elle reste allumée en permanence et sert à trois choses :

1. **Piloter les labs** avec `scripts/lab.py` : construction dans EVE-NG, envoi de configurations, injection de pannes, validation.
2. **Collecter** syslog, traps SNMP et NetFlow, et servir NTP et TFTP aux équipements des labs (chapitres 15, 24).
3. **Automatiser** avec Python, NETCONF/RESTCONF et Ansible (chapitres 28-29).

> 💡 `lab.py` et `topo.py` fonctionnent aussi depuis ton PC Windows, macOS ou Linux : il suffit de Python 3.9+ et de `pip install pyyaml`. La toolbox n'est indispensable qu'à partir des chapitres de services, d'assurance et d'automatisation.

## 1. Créer la VM dans Proxmox

| Paramètre | Valeur |
|---|---|
| ISO | Ubuntu Server 24.04 LTS |
| CPU / RAM / disque | 2 vCPU · 4 Go · 40 Go (sur le SSD) |
| `net0` | vmbr0 (LAN, DHCP ou IP fixe) |
| `net1` | vmbr1 → IP fixe **192.168.250.10/24**, sans passerelle |

Netplan, exemple pour la seconde carte (`/etc/netplan/60-lab.yaml`) :

```yaml
network:
  version: 2
  ethernets:
    ens19:
      addresses: [192.168.250.10/24]
      routes:
        - to: 10.0.0.0/8
          via: 192.168.250.1     # routeur du lab relié à Cloud1 (à partir du ch. 15)
        - to: 172.16.0.0/12
          via: 192.168.250.1
```

## 2. Installer les outils

```bash
git clone https://github.com/cemah2/CCNP_CCIE_Enterprise_Core.git
cd CCNP_CCIE_Enterprise_Core
sudo ./scripts/toolbox/setup-toolbox.sh            # ajoute --with-pyats pour pyATS/Genie (plus lourd)
source ~/.venvs/netcorp/bin/activate
```

| Service | Port | Où lire |
|---|---|---|
| syslog | UDP 514 | `/var/log/netcorp/<ip>.log` |
| traps SNMP | UDP 162 (communauté `NETCORP-RO`) | `/var/log/netcorp/snmptraps.log` |
| NetFlow / IPFIX | UDP 2055 | `nfdump -R /var/cache/nfdump/netcorp -s srcip/bytes` |
| NTP | UDP 123 | `chronyc clients` |
| TFTP | UDP 69 | `/srv/tftp` |

## 3. Les scripts du dépôt

### `scripts/topo.py` — les schémas

Chaque lab est décrit **une seule fois** dans `lab/topology.yaml` : nœuds, positions, liens, interfaces, libellés. `topo.py` en génère :

- `topology.svg`, affiché dans le README sur GitHub ;
- `topology.drawio`, modifiable dans [diagrams.net](https://app.diagrams.net) (bibliothèque de formes Cisco).

```bash
python3 scripts/topo.py part01-forwarding/ch01-packet-forwarding/lab/topology.yaml
python3 scripts/topo.py --all
```

### `scripts/quiz.py` — QCM par chapitre et examens blancs

```bash
python3 scripts/quiz.py --chapitre 8              # révision : corrigé après chaque question, référence au livre
python3 scripts/quiz.py --partie 3 --n 40 --examen   # chronométré, corrigé à la fin, par partie
python3 scripts/quiz.py --examen --n 100 --minutes 120   # examen blanc complet, toutes banques (chapitres + ch. 30)
python3 scripts/quiz.py --liste                   # inventaire des banques
```

Chaque chapitre apporte `quiz.yaml` (20 questions originales, format ENCOR : énoncé, extrait de sortie éventuel, choix, explication, page du livre). Les résultats alimentent `progress.json`, comme les `check`.

### `scripts/lab.py` — EVE-NG en ligne de commande

```bash
export EVE_HOST=192.168.1.50      # IP de ta VM EVE-NG
export EVE_USER=admin             # optionnel (défaut admin)
export EVE_INSECURE=1             # si EVE-NG utilise un certificat auto-signé
# le mot de passe est demandé de façon masquée (ou EVE_PASS)

python3 scripts/lab.py templates                                   # diagnostic : templates/images vus par EVE
python3 scripts/lab.py build  part01-forwarding/ch01-packet-forwarding --start
python3 scripts/lab.py push   part01-forwarding/ch01-packet-forwarding solutions
python3 scripts/lab.py check  part01-forwarding/ch01-packet-forwarding --level 1
python3 scripts/lab.py break  part01-forwarding/ch01-packet-forwarding T3
python3 scripts/lab.py run    part01-forwarding/ch01-packet-forwarding SW1 "show spanning-tree"
python3 scripts/lab.py check  part01-forwarding/ch01-packet-forwarding --level 4   # le lab chronométré (§14) seul
python3 scripts/lab.py ticket part01-forwarding/ch01-packet-forwarding T3 --resolu --note "show interfaces trunk"
python3 scripts/lab.py progress                                     # tableau de bord : checks, QCM, tickets
```

| Sous-commande | Effet |
|---|---|
| `build` | Crée `/CCNP-Workbook/<lab>.unl` via l'API REST d'EVE-NG : nœuds, liens et startup-configs (`lab/initial-configs`) |
| `push` | Envoie des configurations par les consoles telnet, ligne par ligne, et signale les lignes refusées par l'image |
| `check` | Exécute le `checks.py` du chapitre : commandes `show` + pings, puis affiche ✔/✘ avec des indices |
| `break` | Injecte la panne d'un ticket sans t'en montrer le contenu (stocké encodé dans `tickets/pannes/`) |
| `reveal` | Affiche le contenu d'une panne (spoiler) |
| `run` | Exécute une commande sur un nœud et affiche la sortie |

> ⚠️ **Statut** : ces scripts suivent l'API documentée d'EVE-NG mais **n'ont pas encore été testés sur ton serveur** (EVE-NG Pro 7.0.1). Au premier `build`, si une erreur HTTP apparaît, envoie-moi le message complet et la sortie de `python3 scripts/lab.py templates` : je les ajusterai. En attendant, tu peux toujours construire les labs à la main à partir du schéma et coller les fichiers `.cfg`.

## 4. Ajouter le réseau de gestion à un lab (à partir du chapitre 15)

> Les labs qui en ont besoin (chapitre 24) déclarent un nœud `kind: cloud1` dans `topology.yaml` : `lab.py build` crée alors le réseau Cloud1 et ses liens tout seul. Les étapes ci-dessous servent aux labs que tu adaptes à la main.

1. Dans EVE-NG : *Add an object → Network → Cloud1*.
2. Relie une interface de chaque équipement à gérer (ou d'un routeur qui sert de passerelle) à Cloud1.
3. Adresse cette interface en 192.168.250.0/24 (convention : 192.168.250.<ID de l'équipement>, voir [04-netcorp.md](04-netcorp.md)). De préférence, place-la dans une VRF `MGMT` (chapitre 6).
