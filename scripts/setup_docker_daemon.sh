#!/bin/bash
# setup_docker_daemon.sh
# Prepares Docker daemon as a fully-privileged service and grants non-root users access via the 'docker' group.
# Intended for Debian/Ubuntu/Raspberry Pi OS (arm64/armhf)
# Run this script with sudo: sudo ./setup_docker_daemon.sh

set -euo pipefail

USER_TO_ADD=${1:-$SUDO_USER}
if [ -z "$USER_TO_ADD" ]; then
  echo "Usage: sudo $0 <username>" >&2
  exit 1
fi

echo "==> Installing Docker (official repo)"
apt update
apt install -y ca-certificates curl gnupg lsb-release

mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
ARCH=$(dpkg --print-architecture)
CODENAME=$(lsb_release -cs)
cat > /etc/apt/sources.list.d/docker.list <<EOF
# Docker repository
deb [arch=${ARCH} signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu ${CODENAME} stable
EOF

apt update
apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

echo "==> Ensuring docker group exists and adding user '$USER_TO_ADD'"
groupadd --force docker || true
usermod -aG docker "$USER_TO_ADD"

echo "==> Applying systemd docker.socket override to ensure proper socket permissions"
mkdir -p /etc/systemd/system/docker.socket.d
cat > /etc/systemd/system/docker.socket.d/override.conf <<'EOF'
[Socket]
SocketUser=root
SocketGroup=docker
SocketMode=0660
EOF

echo "==> Reloading systemd and restarting docker"
systemctl daemon-reload
systemctl enable --now docker.socket docker.service

echo "==> Fixing /var/run/docker.sock ownership and permissions"
chown root:docker /var/run/docker.sock || true
chmod 660 /var/run/docker.sock || true

echo "==> Test docker command as the target user (you may need to re-login for group changes to take effect)"
echo "Try: su - ${USER_TO_ADD} -c 'docker run --rm hello-world'"

echo "Done. If the target user cannot run docker yet, log out and back in (or reboot) to apply group membership changes."
