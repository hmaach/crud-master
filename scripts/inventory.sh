#!/usr/bin/env bash
# inventory-vm: PostgreSQL (movies_db) + Inventory API.
set -e
export DEBIAN_FRONTEND=noninteractive

apt-get install -y postgresql

# Create the database user and the database (skipped if they already exist).
sudo -u postgres psql -tc "SELECT 1 FROM pg_roles WHERE rolname='$INVENTORY_DB_USER'" | grep -q 1 ||
    sudo -u postgres psql -c "CREATE USER $INVENTORY_DB_USER WITH PASSWORD '$INVENTORY_DB_PASSWORD';"
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname='$INVENTORY_DB_NAME'" | grep -q 1 ||
    sudo -u postgres psql -c "CREATE DATABASE $INVENTORY_DB_NAME OWNER $INVENTORY_DB_USER;"

# Install the app in its own virtual environment and run it with PM2.
cd /vagrant/srcs/inventory-app
python3 -m venv venv
venv/bin/pip install -q -r requirements.txt

pm2 delete inventory_app 2> /dev/null || true
pm2 start server.py --name inventory_app --interpreter venv/bin/python
pm2 save
