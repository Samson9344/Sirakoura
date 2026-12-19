#!/usr/bin/env bash
# Préparation d'un serveur Ubuntu 24.04 (OCI Ampere ARM64 ou autre) pour Sirakoura.
# À lancer UNE fois, en root, sur une machine neuve :  sudo bash deploy/setup-server.sh
# Idempotent : le relancer ne casse rien. Rien n'est acheté, rien n'est ouvert au-delà de 22/80/443.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Lancez ce script avec sudo."; exit 1; }
. /etc/os-release
[ "${ID:-}" = ubuntu ] || echo "Attention : testé pour Ubuntu, système détecté : ${PRETTY_NAME:-inconnu}"

APP_DIR=/opt/sirakoura
ENV_DIR=/etc/sirakoura
BACKUP_DIR=/var/backups/sirakoura
REPO_URL="${REPO_URL:-https://github.com/Samson9344/Sirakoura.git}"
step() { printf '\n\033[1m== %s\033[0m\n' "$1"; }

step "Mises à jour de sécurité automatiques"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get upgrade -yq
apt-get install -yq ca-certificates curl git ufw fail2ban unattended-upgrades
dpkg-reconfigure -f noninteractive unattended-upgrades

step "Docker Engine et Compose (dépôt officiel Docker)"
if ! command -v docker >/dev/null; then
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" >/etc/apt/sources.list.d/docker.list
  apt-get update -q
  apt-get install -yq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
# Journaux Docker bornés (sinon le disque se remplit en silence).
if [ ! -f /etc/docker/daemon.json ]; then
  printf '{\n  "log-driver": "local",\n  "log-opts": {"max-size": "10m", "max-file": "5"}\n}\n' >/etc/docker/daemon.json
  systemctl restart docker
fi
systemctl enable --now docker

step "Pare-feu : SSH, HTTP, HTTPS uniquement"
ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 443/udp
ufw --force enable
# Sur OCI, les images Ubuntu ont aussi des règles iptables (REJECT) : ouvrir 80/443 devant elles.
if iptables -S INPUT 2>/dev/null | grep -q "REJECT"; then
  for port in 80 443; do
    iptables -C INPUT -p tcp --dport "$port" -j ACCEPT 2>/dev/null \
      || iptables -I INPUT 5 -p tcp --dport "$port" -j ACCEPT
  done
  command -v netfilter-persistent >/dev/null && netfilter-persistent save || true
fi
echo "Rappel : ouvrez aussi 80 et 443 dans la « Security List » du réseau OCI (console)."

step "SSH : clés uniquement"
cat >/etc/ssh/sshd_config.d/60-sirakoura.conf <<'SSH'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
SSH
systemctl reload ssh || systemctl reload sshd || true
systemctl enable --now fail2ban

step "Mémoire d'appoint (swap 2 Go)"
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  grep -q /swapfile /etc/fstab || echo "/swapfile none swap sw 0 0" >>/etc/fstab
fi

step "Dossiers de l'application"
install -d -m 755 "$APP_DIR"
install -d -m 700 "$ENV_DIR" "$BACKUP_DIR"
if [ ! -d "$APP_DIR/.git" ]; then
  git clone "$REPO_URL" "$APP_DIR"
fi
if [ ! -f "$ENV_DIR/.env" ]; then
  echo "Il reste à créer $ENV_DIR/.env : lancez  sudo $APP_DIR/deploy/make-prod-env.sh"
fi

step "Sauvegarde quotidienne (3 h 30)"
cat >/etc/cron.d/sirakoura-backup <<CRON
30 3 * * * root $APP_DIR/deploy/backup.sh $BACKUP_DIR >> /var/log/sirakoura-backup.log 2>&1
CRON
chmod 644 /etc/cron.d/sirakoura-backup

step "Terminé"
echo "Serveur prêt. Suite : docs/DEPLOYMENT_OCI.md, étape « Secrets »."
