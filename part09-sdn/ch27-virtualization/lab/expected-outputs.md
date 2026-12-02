# Chapitre 27 — Sorties de référence annotées

Ce chapitre n'a pas de lab EVE-NG : les sorties viennent de l'hôte Proxmox, de la VM EVE-NG et de la toolbox (`ovs-lab.sh up`). Les valeurs exactes dépendent de ton matériel ; ce sont les **formes** qu'il faut savoir lire.

---

## 1. `python3 inventaire.py` — hôte Proxmox (Lab 1.1)

```
Machine            : pve1
Virtualisation     : none                                                           ► systemd-detect-virt : métal nu → hyperviseur de TYPE 1 (KVM dans le noyau)
CPU                : Intel(R) Xeon(R) E-2378G, 16 threads, vmx: oui                 ► VT-x présent : condition de KVM
KVM                : /dev/kvm présent, modules kvm_intel                            ► le noyau Linux EST l'hyperviseur
Imbriquée (nested) : kvm_intel nested = Y                                            ► permet à EVE-NG (une VM) de lancer QEMU/KVM
Ponts              : vmbr0 (enp1s0)                                                 ► commutateur virtuel Linux : les VM s'y branchent par tap
OVS                : non
IOMMU              : DMAR: IOMMU enabled (intel_iommu=on)                           ► prérequis du PCI passthrough / SR-IOV (défi D1)
SR-IOV             : aucune carte avec sriov_totalvfs > 0                           ► pas de VF possibles sur cette carte
Hugepages          : 0 (2048 kB)                                                    ► OVS-DPDK en voudrait (mémoire épinglée, sans défaut de page)
```

## 2. `python3 inventaire.py` — VM EVE-NG (Lab 1.1, 1.3)

```
Virtualisation     : kvm                                                            ► « je suis une VM sous KVM »
CPU                : … vmx: oui                                                      ► visible car Proxmox expose « cpu: host » (qm config : cpu: host)
KVM                : /dev/kvm présent                                               ► virtualisation imbriquée : les c8000v/ASAv tournent accélérés
Ponts              : pnet0, vnet0_1, vnet0_2, …                                     ► un pont Linux PAR LIEN entre deux nœuds
```

```
$ ps -eo pid,rss,args --sort=-rss | grep -E 'qemu|iol' | head -3
 2311 4210324 /opt/qemu/bin/qemu-system-x86_64 -m 4096 … c8000v …                    ► VM complète : ≈ 4 Go de RSS, noyau invité, BIOS
 2455  118904 /opt/unetlab/addons/iol/bin/i86bi_linux_l3-adventerprisek9-ms 1       ► IOL = simple PROCESSUS Linux (≈ 120 Mo) — pas une VM
```

► D'où la remarque du livre : une VM embarque un OS entier (lourde, isolée), un processus/conteneur partage le noyau de l'hôte (léger, démarrage en secondes).

## 3. `qm config <id>` — Proxmox (Lab 1.2)

```
cores: 8
cpu: host                                                                            ► expose les instructions du CPU physique (dont VT-x) à la VM
memory: 32768
net0: virtio=BC:24:11:…,bridge=vmbr0                                                 ► carte paravirtualisée virtio (§4.4) branchée au pont vmbr0
scsi0: local-lvm:vm-100-disk-0,size=200G
```

► Paravirtualisation (virtio) : le pilote invité sait qu'il est virtualisé et parle à l'hyperviseur par une file partagée au lieu d'émuler une carte réelle (e1000) : moins d'interruptions, moins de copies (§4.4 « VNF Performance »).

## 4. `docker` — toolbox (Lab 2.1)

```
$ docker image ls
REPOSITORY   TAG       SIZE
nginx        latest    187MB                                                         ► l'image : couches en lecture seule
alpine       latest    7.8MB
$ docker stats --no-stream
CONTAINER   NAME   CPU %   MEM USAGE / LIMIT    NET I/O
7f2a…       web1   0.00%   3.2MiB / 15.6GiB     1.1kB / 0B                          ► 3 Mo en marche (contre des Go pour une VM)
$ docker run --rm alpine uname -r
6.8.0-45-generic                                                                     ► le même noyau que la toolbox : un conteneur n'a PAS de noyau à lui
```

## 5. `ovs-vsctl show` — toolbox (Lab 2.2)

```
    Bridge br-lab
        Port h1-p
            tag: 10                                                                  ► port d'ACCÈS VLAN 10 (étiquette retirée vers h1)
            Interface h1-p
        Port h2-p
            tag: 10
        Port h3-p
            tag: 20
        Port r1-p
            trunks: [10, 20]                                                         ► TRUNK 802.1Q vers r1 (router on a stick)
            Interface r1-p
        Port br-lab
            Interface br-lab
                type: internal
    ovs_version: "3.3.0"
```

```
$ sudo ovs-appctl fdb/show br-lab
 port  VLAN  MAC                Age
    1    10  6a:1f:…:11          3                                                   ► table MAC par VLAN, comme un vrai commutateur
    4    10  d2:40:…:54          3                                                   ► la MAC de r1-eth0.10 apprise sur le trunk (port 4)
    4    20  d2:40:…:54          1                                                   ► même MAC, VLAN 20 : les deux sous-interfaces de r1
```

## 6. `tcpdump` — W1 / W2

```
$ sudo ip netns exec r1 tcpdump -eni r1-eth0 icmp -c 2
… 6a:1f:…:11 > d2:40:…:54, ethertype 802.1Q (0x8100), length 102: vlan 10, p 0, ethertype IPv4, 172.16.10.11 > 172.16.20.11: ICMP echo request   ► arrive étiqueté 10
… d2:40:…:54 > 8e:03:…:21, ethertype 802.1Q (0x8100), length 102: vlan 20, p 0, ethertype IPv4, 172.16.10.11 > 172.16.20.11: ICMP echo request   ► ressort étiqueté 20 : routé puis renvoyé sur le trunk
$ sudo tcpdump -eni h1-p icmp -c 1
… ethertype IPv4 (0x0800), length 98: 172.16.10.11 > 172.16.20.11: ICMP echo request                                                           ► côté accès : AUCUNE étiquette
```

## 7. `ovs-ofctl dump-flows br-lab` — après le lab chronométré (§14)

```
 cookie=0x0, duration=42.1s, table=0, n_packets=4, n_bytes=392, priority=100,ip,dl_vlan=20,nw_dst=172.16.30.0/24 actions=drop   ► règle OpenFlow : ce que fait un contrôleur SDN (chap. 28) à la main
 cookie=0x0, duration=612.0s, table=0, n_packets=1890, n_bytes=180322, priority=0 actions=NORMAL                                    ► NORMAL = comportement de commutateur classique (apprentissage MAC)
```

► C'est l'illustration la plus concrète du livre : le **plan de contrôle** (qui décide des règles) est séparé du **plan de données** (OVS qui les applique). Avec un contrôleur (`ovs-vsctl set-controller br-lab tcp:…:6653`), ces flux seraient poussés par OpenFlow au lieu d'être tapés.
