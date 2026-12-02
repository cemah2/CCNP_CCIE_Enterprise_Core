# Partie 0 — Plateforme et méthode

À faire **une fois**, avant le chapitre 1 (≈ 3 à 4 h).

| # | Document | Contenu |
|---|---|---|
| 01 | [Proxmox & EVE-NG](01-proxmox-eve-ng.md) | Architecture, réglages de la VM EVE-NG (virtualisation imbriquée, stockage, réseau de gestion), sauvegardes |
| 02 | [Images & ressources](02-images-ressources.md) | Usage de chacune de tes images, budget RAM/CPU, limites et contournements |
| 03 | [Toolbox & scripts](03-toolbox-ubuntu.md) | VM Ubuntu de services (syslog, SNMP, NetFlow, NTP, Python, Ansible), `lab.py`, `topo.py` |
| 04 | [NetCorp](04-netcorp.md) | L'entreprise fil rouge : plan d'adressage IPv4/IPv6, VLAN, AS, conventions |
| 05 | [Méthode](05-methode.md) | Cycle d'un chapitre, niveaux, tags, dépannage, Git, planning |
| 06 | [Blueprint v1.2](06-blueprint-v1.2.md) | Correspondance examen v1.2 ↔ livre ↔ workbook |
| 07 | [Carnet de dépannage](07-carnet-depannage.md) | Fiche de ticket, lecture des symptômes, commandes décisives par technologie, réflexes chronométrés |
| 08 | [Glossaire FR ↔ EN](08-glossaire.md) | Les termes des énoncés d'examen (en anglais) et leur équivalent dans le workbook, formulations typiques des questions |

## Checklist de fin de partie 0

- [ ] `kvm-ok` est positif dans la VM EVE-NG.
- [ ] `pnet1` d'EVE-NG est reliée à vmbr1, et la toolbox répond en 192.168.250.10.
- [ ] `python3 scripts/lab.py templates` liste bien les templates `iol`, `c8000v`, etc.
- [ ] `python3 scripts/lab.py build part01-forwarding/ch01-packet-forwarding --start` crée le lab.
- [ ] Une capture Wireshark fonctionne sur un lien du lab.
- [ ] Anki est installé et les flashcards du chapitre 1 sont importées.
- [ ] `python3 scripts/quiz.py --liste` affiche les banques de QCM, et `python3 scripts/lab.py progress` le tableau de bord (vide).
