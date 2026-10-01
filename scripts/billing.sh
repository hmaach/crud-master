#!/usr/bin/env bash
# billing-vm: PostgreSQL (billing_db) + RabbitMQ + Billing API.
set -e
export DEBIAN_FRONTEND=noninteractive

apt-get install -y postgresql rabbitmq-server

# Create the database user and the database (skipped if they already exist).
sudo -u postgres psql -tc "SELECT 1 FROM pg_roles WHERE rolname='$BILLING_DB_USER'" | grep -q 1 ||
    sudo -u postgres psql -c "CREATE USER $BILLING_DB_USER WITH PASSWORD '$BILLING_DB_PASSWORD';"
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname='$BILLING_DB_NAME'" | grep -q 1 ||
    sudo -u postgres psql -c "CREATE DATABASE $BILLING_DB_NAME OWNER $BILLING_DB_USER;"

# RabbitMQ: the default "guest" user only works from localhost, so we create
# our own user that the gateway can use from its VM. The management plugin
# gives a web UI on port 15672.
systemctl enable --now rabbitmq-server
rabbitmq-plugins enable rabbitmq_management
rabbitmqctl list_users | grep -q "^$RABBITMQ_USER\b" ||
    rabbitmqctl add_user "$RABBITMQ_USER" "$RABBITMQ_PASSWORD"
rabbitmqctl set_user_tags "$RABBITMQ_USER" administrator
rabbitmqctl set_permissions -p / "$RABBITMQ_USER" ".*" ".*" ".*"

# Install the app in its own virtual environment and run it with PM2.
cd /vagrant/srcs/billing-app
python3 -m venv venv
venv/bin/pip install -q -r requirements.txt

pm2 delete billing_app 2> /dev/null || true
pm2 start server.py --name billing_app --interpreter venv/bin/python
pm2 save
