# Chapitre 14 — Sorties de référence annotées

État : `lab/solutions/` (marquage en entrée de R1, policers 1R2C et trTCM, lissage 1 Mb/s avec LLQ/CBWFQ/WRED en sortie WAN, compteurs DSCP sur R3). L'item 1.4 du blueprint est « **interpréter** une configuration QoS » : ces sorties sont exactement ce qu'il faut savoir lire.

---

## 1. `show class-map` — R1 (extrait)

```
 Class Map match-all VOICE (id 1)                                  ► match-all = ET entre les lignes match
   Match   dscp ef (46)
 Class Map match-any CRITICAL (id 4)                               ► match-any = OU ; indispensable pour une liste de DSCP sur plusieurs lignes
   Match   dscp af21 (18) af22 (20) af23 (22)                      ► (une seule ligne « match dscp » avec plusieurs valeurs = OU, même en match-all)
 Class Map match-any class-default (id 0)
   Match any
```

## 2. `show policy-map MARK-PC` — R1 (la configuration, avec les valeurs calculées par IOS)

```
  Policy Map MARK-PC
    Class SCAVENGER-IN
      set dscp cs1
     police 64000 2000 0                                            ► 1R2C : CIR 64 kb/s, Bc par défaut = CIR/32 = 2000 octets (soit Tc = 0,25 s), Be 0
       conform-action transmit
       exceed-action drop
    Class CRITICAL-IN
     police cir 256000 bc 8000 pir 512000 be 16000                  ► trTCM : Bc = CIR/32 = 8000 octets, Be = PIR/32 = 16 000 octets
       conform-action set-dscp-transmit af21                        ► vert
       exceed-action set-dscp-transmit af22                         ► jaune : au-dessus du CIR mais sous le PIR
       violate-action set-dscp-transmit af23                        ► rouge : au-dessus du PIR
    Class class-default
      set dscp default
```

► Tc = Bc × 8 / CIR = 2000 × 8 / 64 000 = **0,25 s** (valeur par défaut d'IOS). Un srTCM (`police 256000 conform … exceed … violate …`, sans `pir`) aurait Bc = Be = 8000 : l'excédent (Be) se remplit avec les jetons non utilisés du Bc.

## 3. `show policy-map interface Ethernet0/1 input` — R1 (compteurs des policers)

```
 Ethernet0/1

  Service-policy input: MARK-PC

    Class-map: SCAVENGER-IN (match-all)
      523 packets, 540012 bytes                                     ► classés ici
      5 minute offered rate 18000 bps, drop rate 11000 bps
      Match: access-group name ACL-STREAMING
      QoS Set
        dscp cs1
          Packets marked 523
      police:
          cir 64000 bps, bc 2000 bytes
        conformed 198 packets, 204456 bytes; actions:
          transmit
        exceeded 325 packets, 335556 bytes; actions:              ► tout ce qui dépasse 64 kb/s est JETÉ (policer : jamais de file d'attente)
          drop
        conformed 7000 bps, exceeded 11000 bps

    Class-map: CRITICAL-IN (match-all)
      ...
      police:
          cir 256000 bps, bc 8000 bytes
          pir 512000 bps, be 16000 bytes
        conformed 310 packets, 320000 bytes; actions:
          set-dscp-transmit af21
        exceeded 290 packets, 299000 bytes; actions:
          set-dscp-transmit af22
        violated 1210 packets, 1249000 bytes; actions:             ► « markdown » : on ne jette pas, on dégrade le marquage (WRED jettera AF23 d'abord)
          set-dscp-transmit af23
```

► Lecture décisive : **offered rate** (ce qui arrive), **drop rate**, et les trois compteurs conformed/exceeded/violated. Une classe à 0 paquet = classification qui ne correspond pas (ACL, DSCP, sens d'application).

## 4. `show policy-map interface Ethernet0/0 input` — R3 (les compteurs DSCP du siège)

```
    Class-map: M-EF (match-all)
      20 packets, 2040 bytes                                        ► seuls les 20 pings du téléphone sont arrivés EF
      Match: dscp ef (46)
    Class-map: M-AF2X (match-any)
      20 packets, 2040 bytes                                        ► les 20 pings « EF » du PC vers les serveurs, remarqués AF2x à la frontière de confiance
      Match: dscp af21 (18) af22 (20) af23 (22)
    Class-map: M-CS1 (match-all)
      18 packets, 1836 bytes                                        ► PC → streaming : CS1, moins 2 paquets jetés par le policer 64 kb/s
      Match: dscp cs1 (8)
    Class-map: M-CS6 (match-all)
      412 packets, 35432 bytes                                      ► les Hello OSPF : CS6 (48) par défaut, trafic de contrôle
      Match: dscp cs6 (48)
    Class-map: class-default (match-any)
      0 packets, 0 bytes
```

## 5. `show policy-map interface Ethernet0/2 output` — R1 (lissage + files, extrait)

```
 Ethernet0/2

  Service-policy output: WAN-SHAPER

    Class-map: class-default (match-any)
      14520 packets, 20118000 bytes
      5 minute offered rate 1210000 bps, drop rate 205000 bps        ► offert 1,21 Mb/s > 1 Mb/s : le shaper absorbe, puis jette quand la file est pleine
      Match: any
      Queueing
      queue limit 64 packets                                        ► profondeur de la file du shaper
      (queue depth/total drops/no-buffer drops) 61/2980/0           ► 61 paquets en attente, 2980 jetés depuis le début
      (pkts output/bytes output) 11540/16100000
      shape (average) cir 1000000, bc 4000, be 4000                 ► Bc = CIR × Tc ; Tc par défaut = 4 ms au-dessus de 320 kb/s → 4000 bits (en dessous : Bc fixé à 8000 bits) ; be = bc
      target shape rate 1000000

      Service-policy : WAN-QUEUING                                  ► la politique ENFANT : les files s'appliquent au débit lissé (1 Mb/s), pas à 10 Mb/s

        queue stats for all priority classes:
          Queueing
          queue limit 64 packets
          (queue depth/total drops/no-buffer drops) 0/0/0            ► la voix n'a RIEN perdu
          (pkts output/bytes output) 200/20400

        Class-map: VOICE (match-all)
          200 packets, 20400 bytes
          Match: dscp ef (46)
          Priority: 30% (300 kbps), burst bytes 7500, b/w exceed drops: 0   ► 30 % de 1 Mb/s = 300 kb/s ; au-delà, en congestion, la voix est POLICÉE (b/w exceed drops)

        Class-map: CRITICAL (match-any)
          8100 packets, 11200000 bytes
          Match: dscp af21 (18) af22 (20) af23 (22)
          Queueing
          queue limit 64 packets
          (queue depth/total drops/no-buffer drops) 40/1800/0
          bandwidth remaining 50%                                   ► 50 % de ce qui reste après la priorité
            Exp-weight-constant: 9 (1/512)                          ► WRED : poids de la moyenne mobile
            Mean queue depth: 38 packets
            dscp     Transmitted      Random drop      Tail drop    Minimum   Maximum   Mark
                       pkts/bytes       pkts/bytes      pkts/bytes   thresh    thresh   prob
            af21      3000/4140000       40/55200           0/0        32        40    1/10    ► seuils : AF21 (drop precedence 1) jeté le PLUS TARD
            af22      2500/3450000      180/248400          0/0        28        40    1/10
            af23      1800/2484000      920/1269600        220/303600  24        40    1/10    ► AF23 jeté le PLUS TÔT : le markdown du trTCM prend tout son sens

        Class-map: SCAVENGER (match-all)
          ...
          bandwidth remaining 5%

        Class-map: class-default (match-any)
          ...
          bandwidth remaining 45%
          Fair-queue: per-flow queue limit 16 packets               ► fair-queue : une file par flux dans la classe par défaut
```

► Pourquoi parent/enfant ? Sur une interface à 10 Mb/s raccordée à un contrat de 1 Mb/s, il n'y a jamais de congestion **locale** : sans shaper, les files (CBWFQ/LLQ) ne s'activent pas et c'est le FAI qui jette, sans distinction. Le shaper crée une congestion artificielle à 1 Mb/s, où les files peuvent travailler.

## 6. Ce que MQC refuse (Lab 2.4)

```
R1(config-pmap-c)# random-detect
Random Detect can't be configured on a class with priority                    ► LLQ = file stricte avec policer implicite, pas de WRED
R1(config-pmap-c)# bandwidth percent 20
Both 'bandwidth remaining percent' and 'bandwidth percent' cannot be configured in the same policy-map   ► une seule méthode par politique
R1(config-if)# service-policy input TEST-SHAPE
Shaping is not supported in input direction (or : Class Based Shaping is only allowed in output)        ► lisser = retarder = en sortie seulement
R1(config-pmap-c)# priority percent 20   (2e classe)
Only one priority class is allowed per policy (sans 'priority level')         ► une seule LLQ, sauf niveaux de priorité (IOS-XE)
```

## 7. `show policy-map interface Ethernet0/0 input` — R2 (le contrat du FAI)

```
  Service-policy input: SP-CONTRACT
    Class-map: class-default (match-any)
      ...
      police:
          cir 1000000 bps, bc 31250 bytes                           ► Bc par défaut = CIR/32 → 31 250 octets (Tc 250 ms)
        conformed 11540 packets, 16100000 bytes; actions:
          transmit
        exceeded 0 packets, 0 bytes; actions:                       ► 0 après le shaper de R1 : R1 n'envoie plus que ce que le contrat accepte
          drop
```

## 8. Ping « voix » pendant la charge (PC1), avant et après la QoS WAN

```
! Avant (Lab 1.1) : la voix partage une FIFO avec la charge
Success rate is 71 percent (142/200), round-trip min/avg/max = 2/318/612 ms        ► pertes ET gigue (max − min = 610 ms) : inutilisable
! Après (Lab 2.2) : LLQ
Success rate is 100 percent (200/200), round-trip min/avg/max = 2/9/21 ms          ► plus de perte, gigue de quelques ms
```

► Les quatre ennemis du chapitre, mesurés : bande passante (le contrat), latence (avg), gigue (max − min), pertes (success rate). Délai de sérialisation d'un paquet de 1 500 octets : 12 ms à 1 Mb/s, 1,2 ms à 10 Mb/s.
