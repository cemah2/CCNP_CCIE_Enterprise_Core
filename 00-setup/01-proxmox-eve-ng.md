# 01 — Proxmox VE + EVE-NG Pro : architecture et réglages

> Objectif : une plateforme stable, qui fait tourner IOL par dizaines **et** les grosses images (SD-WAN, ISE, cat9kv) une à une, avec des sauvegardes.

## 1. Architecture cible

```mermaid
flowchart TB
    subgraph HOST["Serveur Proxmox VE — Xeon E-2378G (8C/16T) · 128 Go"]
        direction TB
        subgraph EVE["VM EVE-NG Pro 7 (virtualisation imbriquée)"]
            IOL["IOL / IOL-L2<br/>(dizaines de nœuds)"]
            QEMU["QEMU : c8000v, cat9kv, ISE,<br/>SD-WAN, Linux, Windows…"]
            PNET0(["pnet0 = Cloud0<br/>(LAN)"])
            PNET1(["pnet1 = Cloud1<br/>(réseau de gestion des labs)"])
        end
        TB["VM toolbox Ubuntu 24.04<br/>Python · Ansible · syslog · SNMP · NetFlow · NTP"]
        VMBR0[["vmbr0 — LAN physique"]]
        VMBR1[["vmbr1 — bridge interne sans port physique<br/>192.168.250.0/24"]]
    end
    PC["Ton PC<br/>navigateur EVE · Wireshark · SSH"]
    PC --- VMBR0
    VMBR0 --- PNET0
    VMBR0 --- TB
    VMBR1 --- PNET1
    VMBR1 --- TB
```

- **vmbr0** : ton réseau local. Il sert à l'interface web d'EVE-NG, aux consoles telnet et à l'accès Internet de la toolbox.
- **vmbr1** : réseau **interne** dédié à la gestion des labs. Un nœud relié au nuage *Cloud1* d'EVE-NG se trouve sur le même segment L2 que la toolbox (192.168.250.10). C'est ce qui permettra à partir du chapitre 15 d'envoyer syslog, SNMP, NetFlow et NTP, et de faire du NETCONF/RESTCONF et de l'Ansible depuis la toolbox.

## 2. Stockage

| Disque | Usage recommandé |
|---|---|
| **NVMe 2 To** | Disque système de la VM EVE-NG, avec les images et les disques des nœuds QEMU. C'est le plus sollicité en E/S (boot de c8000v, ISE, vManage) |
| **SSD 2 To** | VM toolbox, ISO, templates, VM Windows de test |
| **HDD 2 To** | Sauvegardes `vzdump` de la VM EVE-NG (hebdomadaires) et archives d'exports de labs |

## 3. Réglages de la VM EVE-NG dans Proxmox

| Paramètre | Valeur | Pourquoi |
|---|---|---|
| CPU type | **host** | Indispensable : expose VT-x à EVE-NG (virtualisation imbriquée) |
| Sockets × cœurs | 1 × 16 (ou 1 × 14 pour laisser de l'air à Proxmox) | Les 16 threads du Xeon |
| RAM | ≈ 110 Go, **ballooning désactivé** | Proxmox et la toolbox gardent le reste ; le ballooning perturbe QEMU imbriqué |
| Contrôleur disque | VirtIO SCSI single, `iothread=1`, `discard=on`, `ssd=1` | Performances E/S |
| Disque | ≥ 600 Go sur le NVMe | Images QEMU (ISE ≈ 300 Go provisionnés, vManage…) |
| Cartes réseau | `net0` virtio → vmbr0 · `net1` virtio → vmbr1 | Deviennent `pnet0` et `pnet1` dans EVE-NG |
| NUMA | désactivé | Un seul socket |

### Vérifier la virtualisation imbriquée

Sur l'**hôte Proxmox** :

```bash
cat /sys/module/kvm_intel/parameters/nested      # doit afficher Y
# sinon :
echo "options kvm-intel nested=Y" > /etc/modprobe.d/kvm-intel.conf
# arrêter toutes les VM, puis : modprobe -r kvm_intel && modprobe kvm_intel  (ou redémarrer l'hôte)
```

Dans la **VM EVE-NG** :

```bash
egrep -c '(vmx|svm)' /proc/cpuinfo   # > 0
kvm-ok                               # "KVM acceleration can be used"
```

## 4. Réglages côté EVE-NG

```bash
# après tout ajout ou renommage d'image :
/opt/unetlab/wrappers/unl_wrapper -a fixpermissions

# déduplication mémoire (très efficace avec des dizaines d'IOL identiques)
cat /sys/kernel/mm/ksm/run          # 1 = actif
```

- **Interface pnet1** : vérifie dans `/etc/network/interfaces` de la VM EVE-NG que `pnet1` est bien attachée à `eth1`. Dans les labs, le nuage **Cloud1** = pnet1 = vmbr1.
- **Console** : garde la console **telnet** sur les nœuds IOL (réglage par défaut). Les scripts `lab.py` s'en servent pour pousser des configurations et valider les labs.
- **Fonctions Pro utiles** dans ce workbook : capture Wireshark intégrée (clic droit → *Capture*), qualité de lien (délai/perte/gigue sur une liaison : QoS, IP SLA, pannes « indirectes »), et minuteur de lab pour les examens blancs.

## 5. Images : ce qui sert, ce qui ne sert pas

Voir [02-images-ressources.md](02-images-ressources.md).

## 6. Sauvegardes et snapshots

| Quand | Action |
|---|---|
| Avant d'ajouter une image lourde ou de mettre à jour EVE-NG | Snapshot Proxmox de la VM EVE-NG (à supprimer une fois validé) |
| Chaque semaine | `vzdump` de la VM EVE-NG vers le HDD (mode snapshot, compression zstd) |
| Fin de chaque partie du workbook | Export des labs EVE-NG (`.zip`) vers le HDD, ou commit de tes configs dans Git |

> ⚠️ Les snapshots Proxmox d'une VM qui fait tourner des labs consomment vite de l'espace sur le NVMe. Ne les garde pas.

## 7. Règles de vie avec 16 threads

- Tout ce qui est IOL est **léger** : un lab de 20 nœuds IOL tourne confortablement.
- Les images QEMU lourdes (cat9kv, ISE, vManage, nxosv9k, xrv9k) consomment surtout du **CPU au démarrage**. Démarre-les **une à une** (*delay* au démarrage des nœuds dans EVE-NG) et ne fais tourner qu'**un seul gros lab à la fois**.
- Arrête (*Stop*) les labs inutilisés : un nœud IOL arrêté ne coûte rien.
