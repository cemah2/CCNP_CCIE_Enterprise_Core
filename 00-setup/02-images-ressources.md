# 02 — Tes images EVE-NG : usage dans le workbook et budget de ressources

Inventaire réalisé à partir de ta liste (`/opt/unetlab/addons/{iol/bin,qemu,dynamips}`). Les noms exacts sont repris dans [`scripts/eve_kinds.yaml`](../scripts/eve_kinds.yaml) : c'est le **seul fichier à modifier** si tu ajoutes ou renommes une image.

> Les chiffres RAM et vCPU sont des **ordres de grandeur pour un lab** (≈). Ils sont souvent inférieurs aux recommandations de production : ajuste-les si un nœud ne démarre pas.

## Images utilisées

| Image | Kind (`eve_kinds.yaml`) | ≈ RAM / vCPU | Chapitres | Rôle |
|---|---|---|---|---|
| IOL XE L3 17.15 `x86_64_crb_linux-adventerprisek9-ms.iol.bin` | `iol-l3`, `iol-host` | 0,5-1 Go / partagé | 1-16, 24, 26, 29 | **Cheval de bataille** : routage, services, overlay, sécurité, EEM. Simule aussi les PC |
| IOL XE L2 17.15 `x86_64_crb_linux_l2-adventerprisek9-ms.iol.bin` | `iol-l2` | 0,5-1 Go | 1-5, 15, 24 | Switchs L2/L3 : STP, MST, trunks, EtherChannel, SVI, SPAN/RSPAN |
| c8000v 17.15.01a | `c8000v` | 4 Go / 2 | 14, 16, 24, 26, 28 | NETCONF/RESTCONF, ZBFW, Flexible NetFlow, ERSPAN, LISP, VXLAN, IKEv2 |
| c8000v 17.09.04a | `c8000v-sdwan` | 4 Go / 2 | 23 | **cEdge SD-WAN**, compatible avec tes contrôleurs 20.9.x |
| c8000v 17.10.01a | — | 4 Go / 2 | (réserve) | Alternative si une fonction pose problème en 17.15 |
| CSR1000v 17.3.8a | `csr1000v` | 3 Go / 1 | 16, 28 | Alternative plus légère au c8000v (API, LISP) |
| vIOS 15.9 / vIOS-L2 | `vios` | 0,5-1 Go | (réserve) | Plan B si une commande manque sur IOL |
| SD-WAN 20.9.9.1 : vtmgmt / vtsmart / vtbond | `vtmgmt`, `vtsmart`, `vtbond` | ≈ 24 Go/8 · 4 Go/2 · 2 Go/2 | 23, 28 | Manager, Controller, Validator + API SD-WAN Manager |
| SD-WAN 20.7.1 (vtedge…) | — | — | (réserve) | vEdge 20.7 utilisable comme edge avec des contrôleurs 20.9 |
| ISE 3.4 | `ise` | ≈ 16 Go / 4 | 20, 25, 26 | RADIUS/TACACS+, 802.1X/MAB, profils d'administration des équipements |
| cat9kv Q200 / UADP 17.15 | `cat9kv` | ≈ 18 Go / 4 | 1 (bonus), 25 | SDM/TCAM réels, 802.1X avec ISE, TrustSec. **Un seul à la fois** |
| vWLC 8.7.102 | `vwlc` | ≈ 2-8 Go / 1-2 | 18-21 | Configuration d'un WLC AireOS : WLAN, interfaces, RADIUS, WebAuth (aucun AP ne pourra s'y joindre) |
| ASAv 9.22 | `asav` | 2 Go / 1 | 16, 25 | Pair IPsec tiers, illustration NGFW |
| Ubuntu 24.04 server / cloud image | `ubuntu` | 2 Go / 1 | 13, 14, 24, 28, 29 | Hôtes de test : iperf3, récepteurs multicast, serveurs web |
| Lubuntu 20.04 | `lubuntu` | 4 Go / 2 | 20, 25 | Poste avec interface graphique (navigateur pour WebAuth, Wireshark local) |
| Windows 11 Ent 25H2 | `win11` | 6 Go / 2 | 25 | Supplicant 802.1X natif |
| Windows Server 2025 eval | `winserver` | 6 Go / 2 | 25 | Active Directory pour ISE, DHCP |
| VyOS 2026.03 | `vyos` | 1 Go / 1 | 11-12 (option) | FAI « non Cisco » pour BGP |

## Images non utilisées

| Image | Raison |
|---|---|
| Dynamips (c1700 … c7200) | IOS classique 12.4/15.x, sans IOS-XE ni les fonctions du blueprint. IOL est plus léger et plus récent |
| Titanium 7.3 | NX-OS obsolète, remplacé par nxosv9k. Hors du périmètre du livre |
| nxosv9k 10.5, xrv9k 24.3 | Hors du périmètre du livre (tu as choisi de rester sur son contenu). Gardées pour plus tard |

## Budget par type de lab

| Profil | Exemple | ≈ RAM | Remarque |
|---|---|---|---|
| Léger | Chapitres 1-13 : 6 à 20 IOL | 4-15 Go | Plusieurs labs peuvent tourner ensemble |
| Moyen | IOL + 2 à 4 c8000v + 1 Ubuntu | 15-25 Go | Chapitres 14, 16, 24, 28 |
| Lourd | ISE + cat9kv + Windows | 40-50 Go | Chapitre 25 : à faire seul |
| Très lourd | SD-WAN complet (Manager, Controller, Validator, 3 cEdge) | 45-55 Go | Chapitre 23 : à faire seul, nœuds démarrés un par un |

Avec 110 Go alloués à EVE-NG, la RAM n'est jamais le goulot d'étranglement. Le **CPU** (16 threads) l'est pendant les démarrages.

## Ce qui ne peut pas être émulé, et comment on le contourne

| Sujet du livre | Limite | Contournement dans le workbook |
|---|---|---|
| Catalyst Center (ex-DNA Center) | Appliance bien trop gourmande pour ce serveur | API et interface via les **DevNet Sandboxes** de Cisco (gratuites) |
| SD-Access complet | Exige Catalyst Center + ISE + fabric matérielle | Reconstruction **manuelle** du plan de contrôle LISP et du plan de données VXLAN sur c8000v, et étude des workflows |
| Sans-fil (ch. 17-21) | Aucun AP ne peut s'associer dans EVE-NG | Configuration du vWLC, exercices RF sur papier (dBm, EIRP, canaux) et dépannage à partir de sorties fournies. Chapitre à sauter si besoin |
| MACsec, PTP, StackWise | Fonctions matérielles | Lecture et interprétation de configurations (c'est ce que demande le blueprint pour PTP) |
| Performances CEF matériel / TCAM | IOL = tout en logiciel | Bonus cat9kv (SDM, utilisation TCAM) |
