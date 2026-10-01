#!/usr/bin/env bash
# gateway-vm: API Gateway only.
set -e

cd /vagrant/srcs/api-gateway-app
python3 -m venv venv
venv/bin/pip install -q -r requirements.txt

pm2 delete gateway_app 2> /dev/null || true
pm2 start server.py --name gateway_app --interpreter venv/bin/python
pm2 save
