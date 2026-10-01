#!/usr/bin/env bash
# Tools needed on every VM: Python (venv), Node.js and PM2.
set -e
export DEBIAN_FRONTEND=noninteractive

apt-get update -y
apt-get install -y python3 python3-venv python3-pip curl

if ! command -v node > /dev/null; then
    curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
    apt-get install -y nodejs
fi

if ! command -v pm2 > /dev/null; then
    npm install -g pm2
fi

# Restart the PM2 apps automatically when the VM reboots.
pm2 startup systemd -u root --hp /root > /dev/null
