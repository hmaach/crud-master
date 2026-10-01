# CRUD Master

A small movie streaming platform split into three Python microservices, each one
running in its own Vagrant virtual machine.

![Architecture](docs/assets/crud-master-diagram.png)

| Service | What it does | VM | Address |
|---|---|---|---|
| **API Gateway** | Single entry point for clients. Forwards `/api/movies` to Inventory over HTTP and pushes `/api/billing` orders to RabbitMQ. | `gateway-vm` | `192.168.56.12:8000` |
| **Inventory API** | REST CRUD API for movies, stored in PostgreSQL (`movies_db`). | `inventory-vm` | `192.168.56.10:8080` |
| **Billing API** | No HTTP. Reads orders from the RabbitMQ queue `billing_queue` and saves them in PostgreSQL (`orders_db`). | `billing-vm` | RabbitMQ on `192.168.56.11:5672` |

## Stack

- **Python 3 + Flask**: HTTP for the gateway and the inventory
- **SQLAlchemy**: ORM for both databases
- **PostgreSQL**: one database per service
- **RabbitMQ + pika**: message queue between the gateway and billing
- **PM2**: keeps the three Python apps running and restarts them if they crash
- **Vagrant + VirtualBox**: one Ubuntu 22.04 VM per service

## Run it

Requirements on your machine: VirtualBox, Vagrant and Postman.

```bash
vagrant up                    # creates and provisions the 3 VMs (takes a few minutes the first time)
vagrant status                # gateway-vm, inventory-vm and billing-vm should be "running"
vagrant ssh <vm-name>         # open a shell in a VM
```

Inside a VM, the apps are managed with PM2:

```bash
sudo pm2 list
sudo pm2 stop billing_app     # app names: gateway_app, inventory_app, billing_app
sudo pm2 start billing_app
sudo pm2 logs billing_app
```

To stop everything use `vagrant halt`. To start again from scratch use `vagrant destroy -f`.

## Environment variables

All configuration and credentials live in [`.env`](.env). The source code has no
credentials in it. The `Vagrantfile` reads `.env` and passes every variable to the
provisioning scripts. PM2 starts the apps from those scripts, so the apps get the
variables and read them with `os.environ`.

| Variable | Used by | Description |
|---|---|---|
| `INVENTORY_IP`, `BILLING_IP`, `GATEWAY_IP` | Vagrant, gateway | Private IP of each VM |
| `INVENTORY_PORT` | inventory, gateway | Port of the Inventory API (8080) |
| `GATEWAY_PORT` | gateway | Port of the API Gateway (8000) |
| `RABBITMQ_PORT` | gateway, billing | RabbitMQ port (5672) |
| `INVENTORY_DB_NAME`, `INVENTORY_DB_USER`, `INVENTORY_DB_PASSWORD` | inventory | PostgreSQL database and user on `inventory-vm` |
| `BILLING_DB_NAME`, `BILLING_DB_USER`, `BILLING_DB_PASSWORD` | billing | PostgreSQL database and user on `billing-vm` |
| `RABBITMQ_USER`, `RABBITMQ_PASSWORD` | gateway, billing | RabbitMQ user (also used for the web UI) |
| `RABBITMQ_QUEUE` | gateway, billing | Queue name (`billing_queue`) |

> The `.env` file is committed because the subject asks for it. In a real project it must never be committed.

## API

Every request goes through the gateway: `http://192.168.56.12:8000`.

| Method | Path | Description |
|---|---|---|
| GET | `/api/movies` | List all movies |
| GET | `/api/movies?title=name` | List the movies whose title contains `name` |
| POST | `/api/movies` | Create a movie: `{"title": "...", "description": "..."}` |
| DELETE | `/api/movies` | Delete all movies |
| GET | `/api/movies/<id>` | Get one movie |
| PUT | `/api/movies/<id>` | Update one movie |
| DELETE | `/api/movies/<id>` | Delete one movie |
| POST | `/api/billing` | Queue an order: `{"user_id": "3", "number_of_items": "5", "total_amount": "180"}` |

The full OpenAPI documentation of the gateway is in [`docs/openapi.yaml`](docs/openapi.yaml).
You can open it in [Swagger Editor](https://editor.swagger.io).

### Databases

`movies_db`, table `movies`:

| Column | Type |
|---|---|
| `id` | integer, auto-generated primary key |
| `title` | varchar(255), required |
| `description` | text |

`orders_db`, table `orders`:

| Column | Type |
|---|---|
| `id` | integer, auto-generated primary key |
| `user_id` | integer |
| `number_of_items` | integer |
| `total_amount` | numeric(10, 2) |

The tables are created by the apps when they start (`create_all`).

> The subject calls the billing database `billing_db`, but the audit connects to
> `orders_db`. We use `orders_db` so the audit commands work as written. The name is
> set by `BILLING_DB_NAME` in `.env`.

## Testing

### Postman

Import [`docs/postman-collection.json`](docs/postman-collection.json) into Postman and
run the collection. It has a test for every endpoint. The `GATEWAY_URL` variable
points to `http://192.168.56.12:8000`. To use another address, import
[`docs/postman-environment.json`](docs/postman-environment.json) and edit it there.

### Billing resilience

```bash
curl -X POST http://192.168.56.12:8000/api/billing/ -H "Content-Type: application/json" \
     -d '{"user_id": "20", "number_of_items": "99", "total_amount": "250"}'

vagrant ssh billing-vm
sudo pm2 stop billing_app
# send another order with user_id 22 from the host: the gateway still answers 200
sudo rabbitmqctl list_queues name messages      # billing_queue has 1 message waiting
sudo -u postgres psql -d orders_db -c "TABLE orders;"   # user 22 is not there yet
sudo pm2 start billing_app
sudo -u postgres psql -d orders_db -c "TABLE orders;"   # user 22 is now there
```

You can also publish messages by hand with the RabbitMQ web UI at
`http://192.168.56.11:15672`. Log in with `RABBITMQ_USER` / `RABBITMQ_PASSWORD`, open
*Queues → billing_queue → Publish message*, and send a JSON body.

### Run a service without Vagrant

Each app also starts with `python server.py`. It needs PostgreSQL and RabbitMQ
running locally and the variables from `.env` exported:

```bash
cd srcs/inventory-app
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
set -a && source ../../.env && set +a
python server.py
```

## Project structure

```
.
├── .env                        # configuration and credentials
├── Vagrantfile                 # the 3 VMs
├── scripts/
│   ├── common.sh               # every VM: Python, Node.js, PM2
│   ├── inventory.sh            # PostgreSQL + movies_db + inventory_app
│   ├── billing.sh              # PostgreSQL + orders_db + RabbitMQ + billing_app
│   └── gateway.sh              # gateway_app
├── srcs/
│   ├── api-gateway-app/
│   │   ├── app/__init__.py     # Flask app
│   │   ├── app/routes.py       # HTTP proxy to inventory + RabbitMQ publisher
│   │   ├── requirements.txt
│   │   └── server.py
│   ├── inventory-app/
│   │   ├── app/__init__.py     # Flask app + database connection
│   │   ├── app/models.py       # Movie table
│   │   ├── app/routes.py       # CRUD endpoints
│   │   ├── requirements.txt
│   │   └── server.py
│   └── billing-app/
│       ├── app/models.py       # Order table
│       ├── app/consumer.py     # RabbitMQ consumer
│       ├── requirements.txt
│       └── server.py
└── docs/
    ├── openapi.yaml            # gateway API documentation
    ├── postman-collection.json # Postman tests
    └── postman-environment.json
```

## Design choices

- **One VM per service**, as the subject asks. Each database sits on the same VM as
  the only service that uses it, so it is only reached through `localhost`.
- **The gateway does not check movie requests.** It forwards the method, path, query
  string and body to the Inventory API and sends back the same status code and body.
- **Billing goes through RabbitMQ only.** The gateway publishes and answers right
  away, so billing requests still work while the Billing API is stopped.
- **No message is lost.** The queue is durable and messages are published as
  persistent, so they survive a RabbitMQ restart. The consumer acknowledges a message
  only after the order is saved. If the consumer crashes before that, RabbitMQ sends
  the message again. `prefetch_count=1` means it takes one message at a time.
- **Invalid messages are rejected, not retried.** If a message is not valid JSON or a
  field is missing or not a number, the consumer logs it and rejects it, so a bad
  message cannot block the queue.
- **A dedicated RabbitMQ user.** The default `guest` user can only connect from
  localhost, so the gateway VM uses its own user from `.env`.
- **Billing has no Flask.** It has no HTTP endpoint, so it uses plain SQLAlchemy and pika.
- **The provisioning scripts can run again** (`vagrant provision`) without errors: users,
  databases and PM2 apps are only created when they are missing.
- **PM2 runs as root** with a systemd startup hook, so `sudo pm2 list` shows the apps
  and they come back after `vagrant reload`.
