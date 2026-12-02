#!/usr/bin/env python3
"""
Inventaire de virtualisation d'un hôte Linux — Chapitre 27 (Virtualization)

À lancer sur l'hôte Proxmox, sur la VM EVE-NG et sur la toolbox (sans droits root : certaines lignes seront « ? ») :
    python3 inventaire.py            # rapport lisible
    python3 inventaire.py --json     # même chose en JSON (pour comparer les trois machines)

Le script ne modifie rien : il lit /proc, /sys et, s'ils existent, les commandes docker et ovs-vsctl.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def sh(cmd: list[str]) -> str:
    """Exécute une commande en lecture seule ; renvoie '' si elle est absente ou échoue."""
    if not shutil.which(cmd[0]):
        return ""
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def read(path: str) -> str:
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ""


def cpu() -> dict:
    info = read("/proc/cpuinfo")
    model = re.search(r"^model name\s*:\s*(.+)$", info, re.M)
    flags = set((re.search(r"^flags\s*:\s*(.+)$", info, re.M) or ["", ""])[1].split())
    nested = read("/sys/module/kvm_intel/parameters/nested") or read("/sys/module/kvm_amd/parameters/nested")
    return {
        "modele": model.group(1) if model else "?",
        "coeurs_logiques": os.cpu_count(),
        "extensions_virtualisation": "VT-x (vmx)" if "vmx" in flags else "AMD-V (svm)" if "svm" in flags else "absentes",
        "kvm_disponible": os.path.exists("/dev/kvm"),
        "virtualisation_imbriquee": {"Y": "oui", "1": "oui", "N": "non", "0": "non"}.get(nested, "?"),
    }


def platform() -> dict:
    virt = sh(["systemd-detect-virt"]) or "?"
    return {
        "virtualisation_detectee": "non (machine physique)" if virt == "none" else virt,
        "conteneur": sh(["systemd-detect-virt", "--container"]) or "?",
        "proxmox": bool(shutil.which("qm")),
        "eve_ng": os.path.isdir("/opt/unetlab"),
    }


def memory() -> dict:
    mem = read("/proc/meminfo")
    def kb(key):
        m = re.search(rf"^{key}:\s+(\d+)", mem, re.M)
        return int(m.group(1)) if m else 0
    return {
        "ram_totale_go": round(kb("MemTotal") / 1048576, 1),
        "ram_disponible_go": round(kb("MemAvailable") / 1048576, 1),
        "hugepages": kb("HugePages_Total"),
        "taille_hugepage_ko": kb("Hugepagesize"),
    }


def vms() -> dict:
    """Processus QEMU/KVM (Proxmox, EVE-NG) et IOL (EVE-NG) avec leur mémoire résidente."""
    count = {"qemu": 0, "iol": 0}
    rss = {"qemu": 0, "iol": 0}
    for pid in filter(str.isdigit, os.listdir("/proc")):
        cmd = read(f"/proc/{pid}/cmdline").replace("\x00", " ")
        kind = "qemu" if "qemu-system" in cmd else "iol" if ".iol" in cmd or "iol.bin" in cmd else None
        if not kind:
            continue
        status = read(f"/proc/{pid}/status")
        m = re.search(r"^VmRSS:\s+(\d+)", status, re.M)
        count[kind] += 1
        rss[kind] += int(m.group(1)) if m else 0
    return {k: {"processus": count[k], "memoire_go": round(rss[k] / 1048576, 1)} for k in count}


def switching() -> dict:
    bridges = sorted(p.parent.name for p in Path("/sys/class/net").glob("*/bridge"))
    ovs = sh(["ovs-vsctl", "list-br"]).split()
    return {
        "ponts_linux": len(bridges),
        "exemples": bridges[:8],
        "ponts_ovs": ovs,
    }


def io() -> dict:
    groups = list(Path("/sys/kernel/iommu_groups").glob("*")) if os.path.isdir("/sys/kernel/iommu_groups") else []
    sriov = {}
    for f in Path("/sys/class/net").glob("*/device/sriov_totalvfs"):
        sriov[f.parent.parent.name] = int(read(str(f)) or 0)
    return {
        "iommu_active": bool(groups),
        "groupes_iommu": len(groups),
        "cartes_sr_iov": {k: f"{v} VF max" for k, v in sriov.items() if v},
    }


def containers() -> dict:
    out = sh(["docker", "ps", "--format", "{{.Names}} ({{.Image}})"])
    return {
        "docker_installe": bool(shutil.which("docker")),
        "conteneurs_actifs": out.splitlines() if out else [],
    }


def main():
    report = {
        "plateforme": platform(), "processeur": cpu(), "memoire": memory(), "machines_virtuelles": vms(),
        "commutation_virtuelle": switching(), "entrees_sorties": io(), "conteneurs": containers(),
    }
    if "--json" in sys.argv:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return
    for section, values in report.items():
        print(f"\n== {section.replace('_', ' ').capitalize()} ==")
        for k, v in values.items():
            if isinstance(v, dict) and v:
                print(f"  {k.replace('_', ' '):28} " + " · ".join(f"{a} : {b}" for a, b in v.items()))
            else:
                print(f"  {k.replace('_', ' '):28} {v if v not in ([], {}, '') else '—'}")


if __name__ == "__main__":
    main()
