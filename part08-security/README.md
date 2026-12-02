# Partie VIII — Sécurité

| Chapitre | Thèmes | Lab | Statut |
|---|---|---|---|
| [25. Secure Network Access Control](ch25-network-access-control/README.md) | défense contre les menaces, produits Cisco Secure, 802.1X, EAP, MAB, WebAuth, FlexAuth, IBNS 2.0, TrustSec, MACsec | ISE + Catalyst 9000v + Windows 11 ≈ 42 Go (**à faire seul**) | ✅ |
| [26. Network Device Access Control and Infrastructure Security](ch26-device-security/README.md) | ACL, PACL, VACL, mots de passe, privilèges, vty, SSH, AAA (TACACS+), pare-feu par zones, CoPP, durcissement | c8000v + IOL ≈ 7 Go (+ ISE facultatif) | ✅ |

**Blueprint v1.2** : domaine 5.0 Security (20 %), items 5.1, 5.2 et 5.4 (5.3, sécurité des API REST, est traité au chapitre 28 et dans le module Δ).

**Ce que cette partie apporte à NetCorp** : seuls les terminaux identifiés entrent sur le réseau, dans le bon VLAN ; les équipements ne s'administrent qu'en SSH, depuis le VLAN de gestion, avec des comptes centralisés ; Internet et la DMZ sont séparés du siège par un pare-feu.

**Contenu v2 (chaque chapitre)** : `quiz.yaml` (20 QCM format examen : `python3 scripts/quiz.py --chapitre N`), `lab/expected-outputs.md` (sorties `show` annotées), filtres Wireshark dans la section 8, et un **lab chronométré format examen** en section 14 (`check --level 4`).
