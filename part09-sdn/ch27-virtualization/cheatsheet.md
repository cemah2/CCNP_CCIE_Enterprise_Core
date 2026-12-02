# Cheatsheet — Chapitre 27 : Virtualization

## Hyperviseurs, VM, conteneurs

| | Type 1 (bare metal) | Type 2 (hébergé) | Conteneur |
|---|---|---|---|
| Sur | matériel | OS hôte | noyau de l'hôte |
| Exemples | ESXi, KVM (Proxmox), Hyper-V | VMware Workstation / Fusion, VirtualBox | Docker, rkt, LXD, OCI, conteneurs Windows |
| Isolation | OS complet | OS complet | espaces de noms + cgroups |

## Commutation virtuelle

OVS · vSphere Standard Switch (par hôte) et Distributed Switch (centralisé, suit les VM) · Hyper-V Virtual Switch · libvirt. Même fonctions qu'un switch : MAC, VLAN, trunks, miroirs.

```bash
ovs-vsctl add-br br-lab
ovs-vsctl add-port br-lab h1-p tag=10          # accès
ovs-vsctl add-port br-lab r1-p trunks=10,20    # trunk
ovs-vsctl show · ovs-appctl fdb/show br-lab
ip netns add h1 · ip link add a type veth peer name b · ip -n h1 addr add …
docker run -d nginx · docker ps · docker stats --no-stream
```

## NFV (ETSI)

NFVI (ressources) · VNF (fonctions logicielles) · VIM (gère l'NFVI : OpenStack, vCenter) · EM (gère une VNF) · MANO (NFVO + VNFM, cycle de vie) · OSS/BSS.
Avantages : capex/opex, délais, élasticité, ouverture, tests à faible risque.

## Performances d'E/S

Problème : interruptions, copies noyau ↔ utilisateur, changements de contexte.
- **OVS-DPDK** : vSwitch en espace utilisateur, polling, hugepages (coûte des cœurs).
- **PCI passthrough** : carte entière à une VM (IOMMU / VT-d, pas de migration).
- **SR-IOV** : PF découpée en VF ; trafic entre VF en **VEB** (dans la carte) ou **VEPA** (renvoyé au switch).

## Cisco ENFV

MANO = Catalyst Center · VNF = C8000V, ASAv, FTDv, vWAAS, 9800-CL, ThousandEyes, vMX, tiers · NFVIS (Linux, KVM, vSwitch, API, ZTP) · matériel ENCS 5400, C8200 uCPE, UCS.
