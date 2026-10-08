# Project map

Every file in the repository, what it contains, and how much the project needs it.

| Level | Meaning |
|---|---|
| **Required** | The app or the audit breaks without it. Keep it. |
| **Replaceable** | Needed content, but it could be merged into another file or rewritten in another form. |
| **Removable** | Delete it and the app still runs and still passes the audit. |

## Tree

```
.
├── .env                          Required     all configuration and credentials
├── .gitignore                    Removable    keeps venv/ and caches out of git
├── README.md                     Required     how to run, test and why it is built this way
├── Vagrantfile                   Required     defines and provisions the 3 VMs
├── scripts/
│   ├── common.sh                 Replaceable  Python, Node.js and PM2 on every VM
│   ├── inventory.sh              Required     PostgreSQL + movies_db + inventory_app
│   ├── billing.sh                Required     PostgreSQL + orders_db + RabbitMQ + billing_app
│   └── gateway.sh                Required     gateway_app
├── srcs/
│   ├── api-gateway-app/
│   │   ├── server.py             Required     entry point, port 8000
│   │   ├── requirements.txt      Required     flask, requests, pika
│   │   └── app/
│   │       ├── __init__.py       Required     create_app(), JSON 404/405
│   │       └── routes.py         Replaceable  proxy to inventory + publish to RabbitMQ
│   ├── inventory-app/
│   │   ├── server.py             Required     entry point, port 8080
│   │   ├── requirements.txt      Required     flask, flask-sqlalchemy, psycopg2
│   │   └── app/
│   │       ├── __init__.py       Required     create_app(), database URL, create_all()
│   │       ├── models.py         Replaceable  Movie = movies table
│   │       └── routes.py         Replaceable  the 7 CRUD endpoints
│   └── billing-app/
│       ├── server.py             Required     entry point, logging, starts the consumer
│       ├── requirements.txt      Required     sqlalchemy, psycopg2, pika
│       └── app/
│           ├── __init__.py       Required     empty, marks app/ as a package
│           ├── models.py         Replaceable  database engine + Order = orders table
│           └── consumer.py       Replaceable  reads billing_queue, saves, acks
└── docs/
    ├── openapi.yaml              Required     OpenAPI documentation of the gateway
    ├── postman-collection.json   Required     Postman tests, one or more per endpoint
    ├── postman-environment.json  Removable    GATEWAY_URL as a Postman environment
    ├── PROJECT_MAP.md            Removable    this file
    ├── SUBJECT.md                Removable    the project subject
    ├── AUDIT.md                  Removable    the audit questions
    └── assets/
        └── crud-master-diagram.png  Removable  architecture picture shown in the README
```

Not in git, created when you run the project: `.vagrant/` (Vagrant's VM state) and `srcs/*/venv/` (each app's virtual environment). Both are ignored by `.gitignore`.

## Details

### Root

| File | Contains | Level | Why |
|---|---|---|---|
| `.env` | VM IPs, ports, database names, users and passwords, RabbitMQ user and queue name. | Required | The subject says it must exist and be committed. The `Vagrantfile` reads it, and no credential is in the code. |
| `.gitignore` | `venv/`, `__pycache__/`, `.vagrant/`, editor folders, logs. | Removable | The app does not use it, but the subject strongly recommends ignoring `venv/`. Keep it. |
| `README.md` | Overview, how to run, environment variables, API, database schemas, tests, structure, design choices. | Required | The subject asks for it and the audit starts by reading it. |
| `Vagrantfile` | Reads `.env`, defines `inventory-vm`, `billing-vm` and `gateway-vm` with their IPs, runs `common.sh` and then each VM's script. | Required | `vagrant up`, `vagrant status` and `vagrant ssh` depend on it. |

### scripts/

| File | Contains | Level | Why |
|---|---|---|---|
| `common.sh` | Installs `python3-venv`, Node.js 20 and PM2, and registers PM2 with systemd so the apps restart after a reboot. | Replaceable | Its lines could be copied at the top of each VM script. It is a separate file only to avoid repeating them 3 times. |
| `inventory.sh` | Installs PostgreSQL, creates the user and `movies_db` if missing, builds the venv and starts `inventory_app` with PM2. | Required | Without it, `inventory-vm` has no database and no app. |
| `billing.sh` | Installs PostgreSQL and RabbitMQ, creates the user and `orders_db`, creates the RabbitMQ user, enables the web UI, and starts `billing_app` with PM2. | Required | Without it, `billing-vm` has no queue, no database and no consumer. |
| `gateway.sh` | Builds the venv and starts `gateway_app` with PM2. | Required | Without it, nothing listens on port 8000. |

### srcs/api-gateway-app/

| File | Contains | Level | Why |
|---|---|---|---|
| `server.py` | Builds the app and runs it on `GATEWAY_PORT` (8000). | Required | PM2 runs this file, and the subject asks that `python server.py` starts each API. |
| `requirements.txt` | `flask`, `requests`, `pika`, with pinned versions. | Required | The provisioning script installs from it. |
| `app/__init__.py` | `create_app()`: makes the Flask app, accepts trailing slashes, returns JSON for 404 and 405. | Required | `server.py` imports `create_app` from it. |
| `app/routes.py` | `proxy_inventory` forwards `/api/movies` to the Inventory API unchanged. `post_billing` validates the body and `publish` sends it to `billing_queue` as a persistent message. | Replaceable | It is the whole gateway logic, but it could live inside `__init__.py`. |

### srcs/inventory-app/

| File | Contains | Level | Why |
|---|---|---|---|
| `server.py` | Builds the app and runs it on `INVENTORY_PORT` (8080). | Required | Same reason as the gateway. |
| `requirements.txt` | `flask`, `flask-sqlalchemy`, `psycopg2-binary`. | Required | The provisioning script installs from it. |
| `app/__init__.py` | `create_app()`: builds the PostgreSQL URL from `.env`, creates the tables, registers the routes, returns JSON errors. | Required | `server.py` imports `create_app` from it. |
| `app/models.py` | The SQLAlchemy object `db` and the `Movie` model (`id`, `title`, `description`) mapped to the `movies` table. | Replaceable | Could be merged into `__init__.py`. Keeping it separate is the usual Flask layout. |
| `app/routes.py` | GET, POST and DELETE on `/api/movies`, GET, PUT and DELETE on `/api/movies/<id>`, the title filter, 400 and 404 handling. | Replaceable | Could be merged into `__init__.py`. |

### srcs/billing-app/

| File | Contains | Level | Why |
|---|---|---|---|
| `server.py` | Sets up logging (pika logs hidden) and calls `start_consumer()`. | Required | PM2 runs this file. |
| `requirements.txt` | `sqlalchemy`, `psycopg2-binary`, `pika`. No Flask, because billing has no HTTP. | Required | The provisioning script installs from it. |
| `app/__init__.py` | Empty. | Required | Python 3 can import `app` without it, but the structure in the subject lists it. Keep it. |
| `app/models.py` | The database engine built from `.env`, `Session`, and the `Order` model (`id`, `user_id`, `number_of_items`, `total_amount`) mapped to the `orders` table. | Replaceable | Could be merged into `consumer.py`. |
| `app/consumer.py` | Connects to RabbitMQ with retries, declares the durable `billing_queue`, takes one message at a time, saves it, then acks. Invalid messages are rejected without retry. | Replaceable | It is the whole billing logic, but it could live inside `server.py`. |

### docs/

| File | Contains | Level | Why |
|---|---|---|---|
| `openapi.yaml` | OpenAPI 3 description of every gateway endpoint, body and response. | Required | The subject asks for OpenAPI documentation of the gateway, and the audit checks that it matches the behavior. It could also be a `.json` file or a SwaggerHub link. |
| `postman-collection.json` | 11 requests with 18 tests that cover every method of both APIs. The created movie's id is passed from one request to the next. | Required | The subject asks for an exported Postman configuration, and the audit imports it. |
| `postman-environment.json` | One variable, `GATEWAY_URL`. | Removable | The collection already defines `GATEWAY_URL`. This file only makes it easy to point at another address. |
| `PROJECT_MAP.md` | This map. | Removable | A guide for readers, not used by anything. |
| `SUBJECT.md` | The project subject. | Removable | Reference only. Useful to show peers during the audit. |
| `AUDIT.md` | The audit questions. | Removable | Reference only. |
| `assets/crud-master-diagram.png` | Architecture diagram. | Removable | Only shown in `README.md`. If you delete it, remove the image line from the README too. |
