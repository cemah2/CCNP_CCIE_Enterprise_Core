# Chapitre 23 — Lab B : Catalyst SD-WAN 20.9 (guide de montage)

Ce guide complète le [README du chapitre 23](../README.md) : c'est la partie SD-WAN du lab, la plus lourde du workbook.

| | |
|---|---|
| 🖥️ **Ressources** | Manager 24 Go / 8 vCPU · Controller 4 Go · Validator 2 Go · 2 cEdge c8000v 17.9 (4 Go chacun) · 5 IOL ≈ **40 Go** |
| ⏱️ **Durée** | Montage ≈ 3 h la première fois (dont ≈ 1 h de démarrages) · Exercices ≈ 2 h |
| 🔤 **Noms** | La v1.2 parle de *SD-WAN Manager* (vManage), *Controller* (vSmart) et *Validator* (vBond) ; le livre et la CLI 20.9 utilisent encore les anciens noms. |

> ⚠️ **À lire avant de commencer.** Le montage d'un SD-WAN « maison » demande une autorité de certification et l'enregistrement des cEdge : quelques écrans peuvent différer selon ta version exacte. Les commandes ci-dessous sont celles de la 20.9 et de IOS XE 17.9 en mode contrôleur. Les configurations des contrôleurs et des cEdge se poussent avec `lab.py` (mode SD-WAN **expérimental**, jamais testé sur ton serveur) ; en cas d'échec, colle-les à la main depuis [`lab/solutions/`](lab/solutions/) et signale-moi l'erreur.

![Topologie SD-WAN](lab/topology.svg)

## Plan d'adressage

| Élément | system-ip | site-id | VPN 0 (transport) | VPN 512 / service |
|---|---|---|---|---|
| VMANAGE (Manager) | 10.255.0.1 | 100 | eth0 100.64.0.1/24 | eth1 en DHCP sur Cloud0 (GUI) |
| VSMART (Controller) | 10.255.0.2 | 100 | eth0 100.64.0.2/24 | — |
| VBOND (Validator) | 10.255.0.3 | 100 | ge0/0 100.64.0.3/24 (2e carte) | — |
| CE1 (siège) | 10.255.0.11 | 111 | Gi1 100.64.11.11 (biz-internet) · Gi2 10.100.11.11 (mpls) | VPN 10 : Gi3 172.16.10.254/24 |
| CE2 (agence 1) | 10.255.0.12 | 112 | Gi1 100.64.12.12 (biz-internet) · Gi2 10.100.12.12 (mpls) | VPN 10 : Gi3 172.17.10.254/24 |
| Organisation | **NetCorp-Lab** (identique partout, sensible à la casse) | | | |

INET, MPLS, DCSW et les PC sont **fournis prêts**.

## Étape 1 — Construire et démarrer par vagues

```bash
python3 scripts/lab.py build part07-architecture/ch23-fabric/sdwan      # sans --start
```

Dans EVE-NG, démarre d'abord les IOL et VBOND, puis VSMART, puis VMANAGE, puis les deux cEdge : le CPU de ton serveur est le facteur limitant pendant les démarrages.

## Étape 2 — Premier démarrage (à la console)

| Nœud | Actions |
|---|---|
| VBOND, VSMART | connexion `admin` / `admin`, puis nouveau mot de passe `NetCorp123!` |
| VMANAGE | idem, puis choix du disque de données persistantes (`1`), formatage (`y`) : le Manager redémarre (≈ 10-15 min) |
| CE1, CE2 | au prompt IOS XE : `enable`, `controller-mode enable` (confirmer) → redémarrage en mode contrôleur ; puis `admin` / `admin` et nouveau mot de passe `NetCorp123!` |

> `lab.py` se connecte aux consoles SD-WAN avec `SDWAN_USER` / `SDWAN_PASS` (défaut `admin` / `NetCorp123!`).

## Étape 3 — Configuration minimale des contrôleurs

```bash
python3 scripts/lab.py push part07-architecture/ch23-fabric/sdwan solutions --nodes VBOND,VSMART,VMANAGE
```

Contenu (VSMART par exemple) :

```
system
 host-name VSMART
 system-ip 10.255.0.2
 site-id 100
 organization-name NetCorp-Lab
 vbond 100.64.0.3
vpn 0
 interface eth0
  ip address 100.64.0.2/24
  tunnel-interface
   allow-service all
  no shutdown
 ip route 0.0.0.0/0 100.64.0.254
commit
```

Sur le Validator : `vbond 100.64.0.3 local` et `encapsulation ipsec` sous le tunnel-interface de ge0/0. Vérifie : `show interface`, `ping vpn 0 100.64.0.254`.

## Étape 4 — Accéder au Manager

Sur VMANAGE : `show interface vpn 512` donne l'adresse reçue en DHCP sur ton LAN (Cloud0). Ouvre `https://<adresse>` (ou le port 8443 selon la version) avec `admin` / `NetCorp123!`.

**Administration > Settings** :

| Paramètre | Valeur |
|---|---|
| Organization Name | `NetCorp-Lab` |
| vBond (Validator) | `100.64.0.3`, port 12346 |
| Controller Certificate Authorization | **Enterprise Root Certificate** (contenu de `ROOTCA.pem`, étape 5) |
| WAN Edge Cloud Certificate Authorization | **Automated (vManage – signed Certificate)** |

## Étape 5 — L'autorité de certification de l'entreprise

Sur VMANAGE, passe dans le shell Linux avec `vshell` :

```bash
openssl genrsa -out ROOTCA.key 2048
openssl req -x509 -new -nodes -key ROOTCA.key -sha256 -days 3650 \
  -subj "/C=FR/O=NetCorp-Lab/CN=NetCorp-Lab-Root-CA" -out ROOTCA.pem
cat ROOTCA.pem                                           # à coller dans Settings
scp ROOTCA.pem admin@100.64.0.2:/home/admin/             # Controller
scp ROOTCA.pem admin@100.64.0.3:/home/admin/             # Validator
exit
```

Puis, sur **chacun** des trois contrôleurs (CLI Viptela) : `request root-cert-chain install /home/admin/ROOTCA.pem`.

## Étape 6 — Certificats des contrôleurs

1. **Configuration > Devices > Controllers > Add Controller** : Validator 100.64.0.3, puis Controller 100.64.0.2 (identifiants `admin` / `NetCorp123!`, case *Generate CSR* cochée).
2. **Configuration > Certificates > Controllers** : *Generate CSR* pour le Manager lui-même.
3. Pour chaque contrôleur : *View CSR*, copie le texte dans un fichier sur le Manager (`vshell`, puis par exemple `cat > vsmart.csr`), et signe-le :

```bash
openssl x509 -req -in vsmart.csr -CA ROOTCA.pem -CAkey ROOTCA.key -CAcreateserial \
  -out vsmart.crt -days 2000 -sha256
cat vsmart.crt
```

4. **Install Certificate** : colle le certificat signé. Recommence pour le Validator et le Manager.
5. Vérifie sur VSMART : `show control connections` → `vbond` et `vmanage` en **up** ; sur VBOND : `show orchestrator connections`.

Validation : `python3 scripts/lab.py check part07-architecture/ch23-fabric/sdwan --level 1`

## Étape 7 — Les cEdge

1. Configuration de base :

```bash
python3 scripts/lab.py push part07-architecture/ch23-fabric/sdwan solutions --nodes CE1,CE2
```

2. Certificat racine, sur chaque cEdge :

```
copy scp://admin@100.64.0.1/ROOTCA.pem bootflash:ROOTCA.pem
request platform software sdwan root-cert-chain install bootflash:ROOTCA.pem
show sdwan certificate serial        ! note le Chassis number (C8K-…)
```

3. **Configuration > Devices > WAN Edge List > Upload WAN Edge List** : un fichier CSV avec le *chassis number* de chaque cEdge (la fenêtre d'import indique le format attendu par ta version), en cochant *Validate the uploaded WAN Edge List and send to controllers*. La liste affiche ensuite un **token** par cEdge.
4. Activation, sur chaque cEdge :

```
request platform software sdwan vedge_cloud activate chassis-number <C8K-…> token <token>
```

5. Vérifie : `show sdwan control connections`, `show sdwan omp peers`, `show sdwan bfd sessions`, `show sdwan omp routes vpn 10`, puis `ping 172.17.10.11` depuis PC1.

Validation : `python3 scripts/lab.py check part07-architecture/ch23-fabric/sdwan`

> Si un contrôle reste bloqué, lis la colonne d'erreur de `show control connections-history` (Controller, Manager) ou `show sdwan control connection-history` (cEdge) : `CRTVERFL` (certificat), `BIDNTVRFD` (cEdge absent de la liste ou non validé), `ORGNMMIS` (organisation différente). L'horloge compte aussi : des dates très différentes invalident les certificats.

## Exercices sur le lab monté

1. Compte les connexions de contrôle de CE1 : combien vers le Controller, et pourquoi deux ?
2. `show sdwan omp tlocs` sur CE1 : retrouve les TLOC (system-ip, couleur, encapsulation) de CE2.
3. Pourquoi n'y a-t-il pas de session BFD entre la couleur `mpls` de CE1 et la couleur `biz-internet` de CE2 ?
4. Coupe le transport MPLS de CE2 (`shutdown` sur MPLS e0/2) : que deviennent les sessions BFD et le trafic PC1 → PC2 ?
5. Dans le Manager : *Monitor > Devices*, puis le tableau de bord des tunnels. Où lis-tu perte, latence et gigue mesurées par BFD ?

<details>
<summary>✅ Corrigés</summary>

1. Une par couleur (biz-internet et mpls) vers le Controller ; une seule vers le Manager.
2. Deux TLOC pour CE2 : (10.255.0.12, biz-internet, ipsec) et (10.255.0.12, mpls, ipsec).
3. `color mpls restrict` : le TLOC mpls ne forme des tunnels qu'avec des TLOC de même couleur.
4. La session BFD mpls ↔ mpls passe *down* ; le trafic continue par biz-internet.
5. Dans les statistiques des tunnels ou des applications (Monitor) : BFD mesure en permanence perte, latence et gigue ; c'est la base de l'*Application-Aware Routing*.
</details>

## Tickets de dépannage (lab B)

État de départ : lab monté et validé (`check` complet au vert).

```bash
python3 scripts/lab.py break part07-architecture/ch23-fabric/sdwan T1
```

| Ticket | Symptôme | Difficulté |
|---|---|---|
| **T1** | « L'agence est isolée ; CE2 n'établit aucune connexion de contrôle. » | ⭐⭐ |
| **T2** | « Le siège a perdu ses connexions de contrôle ; ses tunnels existants restent un moment. » | ⭐⭐ |
| **T3** | « Plus aucune route OMP n'est échangée ; les cEdge joignent pourtant le Manager. » | ⭐⭐⭐ |
| **T4** | « CE1 a des sessions BFD inattendues entre MPLS et Internet. » | ⭐⭐ |
| **T5** | « L'agence ne passe plus que par Internet. » | ⭐ |
| **T6** | « La route 172.17.10.0/24 est bien dans OMP, mais PC2 ne joint plus rien. » | ⭐ |

<details>
<summary>✅ Causes et corrections</summary>

- **T1** : `organization-name NetCorp-Lab2` sur CE2 : le Validator le rejette. Correction : `organization-name NetCorp-Lab` (config-transaction, commit).
- **T2** : CE1 pointe vers le Validator 100.64.0.33. Correction : `vbond 100.64.0.3`.
- **T3** : le Controller n'a plus de route par défaut : il ne joint plus les transports des cEdge. Correction : `ip route 0.0.0.0/0 100.64.0.254` dans le VPN 0 de VSMART.
- **T4** : la couleur mpls de CE1 a perdu `restrict` : des tunnels se forment avec la couleur biz-internet de CE2. Correction : `color mpls restrict`.
- **T5** : le lien MPLS de CE2 est coupé chez l'opérateur (MPLS e0/2 shutdown). Correction : `no shutdown`.
- **T6** : la passerelle du VPN 10 de CE2 est passée en .1 ; PC2 utilise .254. Correction : `ip address 172.17.10.254 255.255.255.0` sur Gi3.
</details>
