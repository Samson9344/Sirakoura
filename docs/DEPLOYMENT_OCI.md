# Mise en ligne sur OCI (ARM64) : pas-à-pas à cocher

> Rien de ce document n'a été lancé dans le cloud. Les étapes marquées **Minara** demandent ton
> identité, ta carte ou ta décision : je ne peux pas les faire à ta place. Les autres sont des
> commandes à copier-coller, préparées et testées en répétition générale.

## 0. Répétition générale sur ton poste (avant tout compte cloud)

- [ ] `git checkout lot-c && git pull` puis `deploy/rehearse.sh`
- [ ] Le script finit par « Répétition réussie » (12 contrôles : santé, en-têtes de sécurité,
      `check --deploy`, lecture seule, sauvegarde…). Ouvre `https://localhost:8443`.
- [ ] `deploy/rehearse.sh --stop` efface tout (conteneurs, volumes, secrets jetables).

Docker Compose 2.24 ou plus récent est requis (`docker compose version`). Port déjà pris :
`REHEARSAL_HTTPS_PORT=9443 deploy/rehearse.sh`.

Répétition faite le 11/12/2026 sur amd64 : 12/12 contrôles verts, activation du premier
administrateur puis connexion jusqu'à la page de double authentification à travers Caddy,
cookies `Secure`. Mémoire au repos : web 168 Mo, workers 58 Mo chacun, PostgreSQL 97 Mo,
Caddy 15 Mo.

## 1. Compte et machine — **Minara**

- [ ] Créer le compte Oracle Cloud (carte bancaire demandée pour vérifier l'identité, même pour
      l'offre gratuite).
- [ ] Choisir la **région d'origine** avec soin : elle est définitive, et les ressources
      gratuites n'existent que dans cette région.
- [ ] Créer l'instance : Ubuntu 24.04, forme `VM.Standard.A1.Flex`. L'offre Always Free donne
      **2 OCPU et 12 Go** au total depuis le 15/06/2026 (c'était 4 et 24). 1 OCPU / 6 Go suffit
      largement à Sirakoura.
- [ ] Coller ta clé SSH publique à la création. Noter l'adresse IP publique.
- [ ] Dans la « Security List » du réseau : autoriser TCP 80 et 443 en entrée (22 y est déjà).

**À savoir — décision Minara :** Oracle peut récupérer une instance Always Free jugée inactive
(sur 7 jours, CPU au 95e centile, réseau et mémoire sous 20 %). Sirakoura consomme peu, donc ce
risque est réel. Deux options : accepter le risque (les sauvegardes permettent de remonter) ou
passer le compte en « Pay As You Go » (les ressources gratuites le restent, mais tout
dépassement serait facturé).

## 2. Domaine — **Minara**

- [ ] Choisir le domaine ou sous-domaine (ex. `sirakoura.<ton-domaine>`).
- [ ] Créer un enregistrement DNS `A` vers l'IP publique de l'instance.
- [ ] Vérifier : `dig +short <domaine>` renvoie l'IP.

## 3. Préparer le serveur (commandes, 10 minutes)

```bash
ssh ubuntu@<IP>
git clone https://github.com/Samson9344/Sirakoura.git /tmp/sirakoura
sudo bash /tmp/sirakoura/deploy/setup-server.sh
```

- [ ] Le script finit par « Serveur prêt ». Il installe les mises à jour de sécurité
      automatiques, Docker, le pare-feu (22/80/443), fail2ban, coupe la connexion SSH par mot
      de passe, ajoute 2 Go de swap, clone le dépôt dans `/opt/sirakoura` et planifie la
      sauvegarde quotidienne (3 h 30).
- [ ] **Avant de fermer ta session SSH**, ouvre-en une seconde pour vérifier que la connexion
      par clé marche toujours.

## 4. Secrets

```bash
sudo /opt/sirakoura/deploy/make-prod-env.sh
```

- [ ] Répondre : domaine et e-mail pour Let's Encrypt. Le fichier `/etc/sirakoura/.env` est créé
      en mode 600, avec des secrets générés sur le serveur et jamais affichés. La veille réelle
      gratuite y est configurée ; DeepSeek reste interdit.
- [ ] Ne jamais copier ce fichier dans le dépôt, une capture ou un message.

## 5. Premier démarrage

```bash
cd /opt/sirakoura
sudo docker build -t sirakoura:local .                      # natif ARM64, 3 à 5 minutes
sudo docker compose -f deploy/compose.prod.yaml up -d        # migration d'abord, puis le reste
sudo docker compose -f deploy/compose.prod.yaml exec web python manage.py check --deploy
sudo docker compose -f deploy/compose.prod.yaml exec web \
  python manage.py bootstrap_admin <ton-email> --nom "<Ton nom>" --base-url https://<domaine>
```

- [ ] Ouvrir le lien d'activation, choisir le mot de passe, configurer la double
      authentification.
- [ ] Données réelles : `… exec web python manage.py import_reference_data`, puis relire et
      publier les fiches depuis `/gestion/`.
- [ ] Pas de `load_demo` en production.

## 6. Contrôles après mise en ligne

- [ ] `curl -fsS https://<domaine>/sante/` → `{"status": "ok"}`
- [ ] `http://` redirige vers `https://`, certificat valide (cadenas).
- [ ] `/gestion/` exige la connexion puis le code TOTP.
- [ ] `sudo /opt/sirakoura/deploy/backup.sh` crée une archive dans `/var/backups/sirakoura`.
- [ ] Veille : l'allumer dans `/gestion/veille/` quand tu le décides.

## Mise à jour

```bash
cd /opt/sirakoura && sudo git pull
sudo deploy/backup.sh                                        # toujours avant une migration
sudo docker build -t sirakoura:local .
sudo docker compose -f deploy/compose.prod.yaml up -d
```

Retour arrière : reprendre le commit précédent, reconstruire l'image, puis
`sudo deploy/restore.sh <archive>` si une migration a déjà modifié la base.

## Décisions qui restent à Minara

| Sujet | Défaut préparé |
|---|---|
| Compte OCI, région, carte | — |
| Pay As You Go (évite la récupération d'instance inactive) | non |
| Domaine | — |
| Copie des sauvegardes hors de la machine | non (archives locales, 14 jours) |
| Publication de l'image dans un registre | non (construite sur le serveur) |
| Préchargement HSTS | non (HSTS actif un an, sans `preload`) |
| Clé DeepSeek et appels facturables | non |

## Image

La CI construit l'image pour `linux/amd64` et `linux/arm64` sans la publier. Sur le serveur,
elle est construite sur place (natif ARM64). `compose.prod.yaml` utilise `SIRAKOURA_IMAGE`,
`sirakoura:local` par défaut.
