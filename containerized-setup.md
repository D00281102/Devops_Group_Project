## Overview

The IoT Control System runs using Docker Compose. It includes the web application, FastAPI backend, PostgreSQL database, Kafka, MQTT, sensor simulators, actuator simulator and Grafana dashboard.

The current setup does not require users to install Kafka, Mosquitto or Python manually on their computers.

## Prerequisites

- Docker Desktop installed and running
- Git installed
- Access to the project repository

## Setup Instructions

### 1. Clone the repository

```powershell
git clone https://github.com/D00281102/Devops_Group_Project.git
cd DevOps_Group_Project
```

### 2. Configure environment variables

Create a local environment file:

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure the required passwords and application secrets.

Important:
- Use a secure password for the database.
- `CONTROL_DB_PASSWORD` and `GF_DATASOURCE_PASSWORD` must match.
- Set a secure `AUTH_SECRET_KEY`.
- Never commit `.env` to Git.

### 3. Build and start the application

Run:

```powershell
docker compose up -d --build
```

Check the containers:

```powershell
docker compose ps
```

### 4. Access the application

| Component | Address |
|---|---|
| IoT Control Centre | http://localhost:8082 |
| Grafana direct access | http://localhost:3001 |
| Kafka UI | http://localhost:8081 |
| FastAPI documentation | http://localhost:8000/docs |

Users can also access Grafana through the Grafana Analytics option in the website sidebar.

Grafana currently uses its own separate login; website authentication and Grafana authentication are not integrated through single sign-on.

### 5. Sensor simulation

The project includes two sensor datasets:

- `Prototype/data/iot_telemetry_sample.csv`
- `Prototype/data/building_2.csv`

The sample dataset is used by the Building 1 sensor simulator. The original large development dataset is not required for the standard setup.

The sensor simulators publish readings through Mosquitto MQTT. Kafka processes the telemetry, the consumer inserts readings into PostgreSQL, and Grafana displays the sensor data.

### 6. Useful Docker commands

Check running services:

```powershell
docker compose ps
```

View service logs:

```powershell
docker compose logs -f
```

View a specific service:

```powershell
docker compose logs -f telemetry-consumer
```

Restart the application:

```powershell
docker compose restart
```

Stop the application without deleting database volumes:

```powershell
docker compose down
```

**Important:** Do not use `docker compose down -v` during normal shutdown because it removes the Compose-managed volumes and can delete stored database and Grafana data.

## Troubleshooting

If the website displays API errors after containers have been recreated, restart the frontend proxy:

```powershell
docker compose restart control-ui
```

If a service fails to start, inspect its logs:

```powershell
docker compose logs --tail=50 <service-name>
```

For the current service configuration, always refer to `docker-compose.yml` and `.env.example`.

---

# Containerised IoT and Kafka Setup

This guide covers the project's Docker Compose setup, including PostgreSQL
with a persistent data volume, Kafka, Kafka UI, the Python MQTT-to-Kafka bridge, Mosquitto,
the Sensor Simulator, Control Logic, Actuator Simulator, the Control API,
and Grafana. The Windows-hosted Kafka consumer can also write telemetry to
the PostgreSQL container through the published host port.

The current Compose stack uses a Python bridge for MQTT-to-Kafka forwarding;
the previous Kafka Connect plugin setup is no longer required.

For the current containerised Sensor Simulator, Control Logic, Actuator Simulator and Mosquitto setup, see **Dockerised IoT Control System â€” SCRUM-102** further down this document.

For the original manual Windows setup, see [local-setup.md](local-setup.md).

## Architecture
```text

Sensor Simulator (Docker) or Data_Sensor.py (Windows)
    |
    | MQTT: mosquitto:1883 (Docker) or localhost:1883 (Windows)
    v
Mosquitto in Docker
    |
    | MQTT: mosquitto:1883
    v
Python MQTT-to-Kafka bridge in Docker
    |
    | Kafka: kafka:9093
    v
Kafka in Docker
    |
    +--> Kafka UI in Docker: http://localhost:8081
    |
    +--> Database consumer on Windows
              |
              v
        PostgreSQL in Docker
        (`iot_telemetry_data`, persistent volume)
=======

Data_Sensor.py

Â  Â  |

Â  Â  | MQTT: localhost:1883

Â  Â  v

Mosquitto on Windows

Â  Â  |

Â  Â  | MQTT source connector

Â  Â  v

Kafka Connect in Docker

Â  Â  |

Â  Â  | Kafka: localhost:9092

Â  Â  v

Kafka in Docker

Â  Â  |

Â  Â  +--> Kafka UI in Docker: http://localhost:8080

Â  Â  |

Â  Â  +--> Kafka consumer on Windows

c87348d31fe21f580ffeab3f8440725126810b62
```

## Prerequisites
Install and start:

- Docker Desktop

- Python 3

Mosquitto does not need to be installed or started separately. Compose runs
it using the configuration file at:

```text

Prototype/mosquitto.conf

```

The startup script creates Kafka topics through `kafka-python`; neither a
local Kafka installation nor command-line tools inside the container are
required.

The dataset must be located at:

```text

Prototype/data/iot_telemetry_data.csv

```

Install the Python dependency:

```powershell

py -m pip install -r Prototype/requirements.txt

```

## PostgreSQL databases and initialization

Compose runs one PostgreSQL server with persistent storage in the
`postgres_data` volume. It initializes the telemetry database (the `DB_NAME`,
`postgres` by default) and a separate `control_settings_db`. Authentication
and control tables share `control_settings_db`, matching the combined
SCRUM-111 schema and the application's building/device relationships.

The `database-init` service creates the control database if needed, then
idempotently initializes the telemetry table, default control settings, and
authentication/building tables. The API and Control Logic wait for that
service to complete before starting. The initializer can also run against an
existing PostgreSQL volume without deleting its data.

Create `Prototype/.env` from `.env.example`, set `DB_PASSWORD` and
`AUTH_SECRET_KEY` to private values, and set `CONTROL_DB_PASSWORD` and
`AUTH_DB_PASSWORD` to the same PostgreSQL password. Start the stack from the
repository root:

```powershell
docker compose --env-file Prototype/.env up -d
```

Windows-hosted applications connect at `localhost:5434`; Compose services
connect to `postgres:5432`. Do not run `docker compose down -v` unless you
intend to delete the persistent PostgreSQL data.

Confirm both databases and their tables were initialized:

```powershell
docker compose --env-file Prototype/.env exec postgres psql -U postgres -d postgres -c "\dt"
docker compose --env-file Prototype/.env exec postgres psql -U postgres -d control_settings_db -c "\dt"
```

## Move the existing database into Docker

Back up the existing local PostgreSQL database before stopping it. Run from
the repository root while local PostgreSQL is running:

```powershell
New-Item -ItemType Directory -Force .\Prototype\data
pg_dump -h localhost -p 5434 -U postgres -d postgres --no-owner --no-acl -f .\Prototype\data\telemetry-backup.sql
```

The backup path is gitignored because it contains database data. If local
PostgreSQL occupies port 5434, stop its Windows service after creating the
backup. For PostgreSQL 17, run Administrator PowerShell:

```powershell
Stop-Service postgresql-x64-17
```

Start the PostgreSQL container with the credentials from `Prototype/.env`:

```powershell
docker compose --env-file Prototype/.env up -d postgres
```

For an empty Docker volume, wait until the telemetry backup has been restored
before starting `database-init`; the initializer creates the telemetry table.

Wait for `docker compose --env-file Prototype/.env ps postgres` to show the
container as healthy.

Restore the backup into the container:

```powershell
psql -h localhost -p 5434 -U postgres -d postgres -v ON_ERROR_STOP=1 -f .\Prototype\data\telemetry-backup.sql
```

Then initialize the remaining tables and the control/authentication database:

```powershell
docker compose --env-file Prototype/.env run --rm database-init
```

The compose service keeps the database in the `postgres_data` named volume.
Restarting or running `docker compose --env-file Prototype/.env down`
preserves the data. Avoid `docker compose --env-file Prototype/.env down -v`,
which deletes that volume.

## Network Addresses
Windows applications use the ports:

```text

Kafka: 127.0.0.1:9092

MQTT: localhost:1883

Kafka UI: http://localhost:8081
```

Docker containers use these internal addresses:

```text

Kafka: kafka:9093

MQTT: mosquitto:1883

```

Kafka UI is configured to use `kafka:9093` in `docker-compose.yml`.
The Windows API and database consumer connect to PostgreSQL at
`localhost:5434`, as configured in `Prototype/.env`. Other Docker services
can connect to PostgreSQL using `postgres:5432`.

## Start the Kafka Services Automatically
From the project root:

The Kafka startup script starts PostgreSQL, Mosquitto, Kafka, Kafka UI,
the MQTT-to-Kafka bridge, the Kafka topic, and a Python consumer
that writes records into the same PostgreSQL
`iot_telemetry_data` table. The consumer uses the `Prototype/.env` settings
shared with the API. Mosquitto uses the project's `Prototype/mosquitto.conf`
configuration.

Run it from the project root:

```powershell
Set-Location "C:\Devops_Group_Project"
py .\Prototype\scripts\start_kafka.py

```

Leave this terminal running; it remains attached to the database consumer.
Start the sensor in another terminal using the command in **Start the Sensor**.

Check the containers:

```powershell
docker compose --env-file Prototype/.env ps
```

Follow Kafka logs if needed:

```powershell
docker compose --env-file Prototype/.env logs -f kafka
```

Verify that Kafka is reachable from Windows:

```powershell

Test-NetConnection 127.0.0.1 -Port 9092

```

The result should contain:

```text

TcpTestSucceeded : True

```

Open Kafka UI at:

```text
http://localhost:8081
```

The script waits for Kafka before creating `sensor-telemetry`. The Python
bridge subscribes to `sensors/telemetry` and forwards the original payload to
that Kafka topic.

Check the running services:

```powershell
docker compose --env-file Prototype/.env ps
```

Follow bridge logs to verify it subscribed and is forwarding messages:

```powershell
docker compose --env-file Prototype/.env logs -f mqtt-kafka-bridge
```

## MQTT Subscriber (Optional)
Mosquitto is started automatically by `start_kafka.py`, so it does not need to be started manually.

To monitor the MQTT sensor messages in a separate terminal, run:

```powershell

& "C:\Program Files\mosquitto\mosquitto_sub.exe" `

Â -h localhost `

Â -p 1883 `

Â -t sensors/telemetry `

Â -v

```

## Start the Sensor
```powershell

Set-Location "C:\Devops_Group_Project"

py .\Prototype\Data_Sensor.py

```

The sensor publishes to `localhost:1883`, which Compose publishes from the
Docker Mosquitto container to Windows.

## View Data in Kafka UI

1. Open `http://localhost:8081`.
2. Select the `local` cluster.

3. Open the `sensor-telemetry` topic.

4. Select the `Messages` tab.

5. Set the value format to `String` or `UTF-8`.

6. Refresh the messages.

The topic should contain the JSON sensor records.

## Stop the Setup
Stop the Windows processes with `Ctrl+C`, then stop Docker services:

```powershell
docker compose --env-file Prototype/.env down
```

This stops containers but preserves the PostgreSQL volume and its data. Do
not use `docker compose --env-file Prototype/.env down -v` unless you
intentionally want to delete the database volume and stored Kafka data.

## Previous Setup Scope (Historical)

The current Compose file runs PostgreSQL, Kafka, Kafka UI, the Python
MQTT-to-Kafka bridge, Mosquitto, Grafana, and the IoT control components in
Docker. The Windows database consumer connects to PostgreSQL using
`Prototype/.env`.

## Dockerised IoT Control System — 21/10/26 updated

=======
## Dockerised IoT Control System â€” 21/10/26 updated c87348d31fe21f580ffeab3f8440725126810b62
### Overview

The IoT control components have been containerised using Docker Compose. The system reads sensor data from a CSV file, publishes readings through MQTT, evaluates configurable control rules and sends commands to an actuator simulator.

The relevant services are:


- `mosquitto` — MQTT broker
- `sensor-simulator` — publishes CSV sensor readings
- `control-logic` — processes sensor readings and applies PostgreSQL control settings
- `actuator-simulator` — receives and simulates actuator commands
=======
- `mosquitto` â€” MQTT broker

- `sensor-simulator` â€” publishes CSV sensor readings

- `control-logic` â€” processes sensor readings and applies PostgreSQL control settings

- `actuator-simulator` â€” receives and simulates actuator commands
 c87348d31fe21f580ffeab3f8440725126810b62

### MQTT Topics

| Topic | Purpose |
|---|---|
| `sensors/telemetry` | Sensor readings published by the Sensor Simulator |
| `actuators/commands` | Commands published by Control Logic |

All three Python services connect to the Docker MQTT broker using `mosquitto:1883`.

### Starting the Containers

Open PowerShell in the project root directory.

Ensure Docker Desktop is running. Compose initializes the telemetry database
and the combined control/authentication `control_settings_db` on the same
PostgreSQL server.

Create `Prototype/.env` from the repository's `.env.example`. Set private
values for `DB_PASSWORD` and `AUTH_SECRET_KEY`. The control and authentication
database names should both be `control_settings_db`, with the same PostgreSQL
user and password:

```dotenv
DB_HOST=localhost
DB_PORT=5434
DB_NAME=postgres
DB_USER=postgres
DB_PASSWORD=choose_a_private_password
CONTROL_DB_HOST=localhost
CONTROL_DB_PORT=5434
CONTROL_DB_NAME=control_settings_db
CONTROL_DB_USER=postgres
CONTROL_DB_PASSWORD=choose_a_private_password
AUTH_DB_HOST=localhost
AUTH_DB_PORT=5434
AUTH_DB_NAME=control_settings_db
AUTH_DB_USER=postgres
AUTH_DB_PASSWORD=choose_a_private_password
AUTH_SECRET_KEY=replace_with_a_secure_random_secret
```

Do not commit `.env` files or database passwords to Git. Set any Grafana or
Control Logic-specific variables needed by your local setup in this file as
well. Use `--env-file Prototype/.env` with Compose commands so all services
receive the same values.

Build and start the four IoT services:

```powershell
docker compose --env-file Prototype/.env up -d --build mosquitto control-logic actuator-simulator
```

Start or replay the Sensor Simulator:

```powershell
docker compose --env-file Prototype/.env up -d --force-recreate sensor-simulator
```

Check container status:

```powershell
docker compose --env-file Prototype/.env ps
```

### PostgreSQL Configuration

The telemetry API and Kafka consumer connect to the Compose PostgreSQL
service through `localhost:5434` from Windows. The Dockerized Control Logic
connects to the PostgreSQL server by the Compose hostname `postgres` on port
5432. Its control/authentication database is `control_settings_db`.

The Docker Compose configuration uses:

| Variable | Current value |
|---|---|
| `DB_HOST` | `postgres` inside Docker; `localhost` on Windows |
| `DB_PORT` | `5432` inside Docker; `5434` on Windows |
| `DB_NAME` | `postgres` by default |
| `CONTROL_DB_HOST` | `postgres` inside Docker; `localhost` on Windows |
| `CONTROL_DB_PORT` | `5432` inside Docker; `5434` on Windows |
| `CONTROL_DB_NAME` | `control_settings_db` by default |
| `AUTH_DB_NAME` | Same as `CONTROL_DB_NAME` |

`database-init` creates and initializes `control_settings_db` on the Compose
PostgreSQL server. The Compose API and Control Logic services use the internal
Docker hostname; local Windows processes use the published host port.

Control settings are retrieved from the `control_settings` table, including:

- `temperature_threshold`
- `humidity_threshold`
- `light_enabled`

The Control Logic uses these saved values to determine which actuator commands to publish.

### Testing the Sensor-to-Actuator Flow

Check that the Sensor Simulator publishes CSV readings:

```powershell
docker compose --env-file Prototype/.env logs --tail=50 sensor-simulator
```

Check that Control Logic receives sensor readings and publishes commands:

```powershell
docker compose --env-file Prototype/.env logs --tail=100 control-logic
```

Check that the Actuator Simulator receives commands:

```powershell
docker compose --env-file Prototype/.env logs --tail=50 actuator-simulator
```

The expected flow is:

```text
Data_Sensor.py

    |
    v
Mosquitto MQTT (sensors/telemetry)
    |
    v
Control_Logic.py
    |
    +-- PostgreSQL control settings
    |
    v
Mosquitto MQTT (actuators/commands)
    |
    v
=======

Â  Â  |

Â  Â  v

Mosquitto MQTT (sensors/telemetry)

Â  Â  |

Â  Â  v

Control_Logic.py

Â  Â  |

Â  Â  +-- PostgreSQL control settings

Â  Â  |

Â  Â  v

Mosquitto MQTT (actuators/commands)

Â  Â  |

Â  Â  v

 c87348d31fe21f580ffeab3f8440725126810b62
Actuator_Simulator.py
```

### Testing Completed

The following tests were completed during SCRUM-102:

- All four IoT components started successfully using Docker Compose.
- The Sensor Simulator published 10 readings from the IoT CSV dataset.
- Control Logic received live MQTT sensor messages.
- Control Logic successfully retrieved PostgreSQL settings.
- Readings exceeding the configured humidity threshold generated Dehumidifier ON commands.
- The Actuator Simulator received and simulated the commands.
- A separate below-threshold test generated no actuator commands.

### Group Handover Notes

The IoT control components have been containerised and tested together.

Before the full group deployment, the following integration points should be reviewed:

1. Confirm that `database-init` completes successfully and both applications
   connect to the initialized `control_settings_db`.
2. Verify that the Python bridge forwards sensor messages from MQTT to Kafka.
3. Confirm that the bridge works on the target operating system without a
   host-specific Kafka plugin path.
4. Confirm that all services start correctly using the local
   `Prototype/.env`.
5. Retest the complete sensor, Kafka, telemetry database, control and
   actuator flow after starting the merged Compose stack.

### Stopping the Services

Stop the IoT components without removing the rest of the group's running services:

```powershell
docker compose --env-file Prototype/.env stop sensor-simulator control-logic actuator-simulator mosquitto
```

The MQTT broker currently allows anonymous connections for local development. Authentication and appropriate access controls should be added before production deployment.

## Control API

The Control API runs as a Docker Compose service alongside the other project components. It provides API endpoints for accessing and managing the control system.

### Prerequisites

- Docker Desktop is installed and running.
- The project repository has been cloned.
- The required environment variables and database settings are configured in the project's local `.env` file.

Do not commit passwords or other secrets to Git.

### Start the Control API

Run these commands from the project root:

```powershell
docker compose --env-file Prototype/.env config --quiet
docker compose --env-file Prototype/.env up -d --build control-api
```

Check the service status:

```powershell
docker compose --env-file Prototype/.env ps control-api
```

View the API logs if needed:

```powershell
docker compose --env-file Prototype/.env logs --tail=50 control-api
```

### Access the API

Once the service is running, open the interactive API documentation:

`http://localhost:8000/docs`

### Stop the Control API

To stop only the Control API:

```powershell
docker compose --env-file Prototype/.env stop control-api
```

To rebuild and restart it after code changes:

```powershell
docker compose --env-file Prototype/.env up -d --build control-api
```

### Troubleshooting

- If the container does not start, check the logs using `docker compose --env-file Prototype/.env logs control-api`.
- If port 8000 is already in use, check for another service using that port.
- If the API cannot connect to the database, check the `.env` settings and confirm that the database service or configured database host is reachable.
- If the Compose configuration is invalid, run `docker compose --env-file Prototype/.env config` to display the resolved configuration and look for errors.

## One-command local CI and Compose run


From the repository root in PowerShell, run:
=======
---

## 7. User Authentication API (SCRUM-140)
The API includes user registration and login functionality using FastAPI, PostgreSQL, Argon2id password hashing and JSON Web Tokens (JWT).

Authentication uses a separate PostgreSQL database connection from the telemetry and control-settings connections.

### 7.1 Authentication endpoints
| Method | Path | Purpose | Expected response |

|---|---|---|---|

| POST | `/auth/register` | Register a new user | 201 Created |

| POST | `/auth/login` | Authenticate an existing user | 200 OK |

| GET | `/auth/me` | Retrieve the currently authenticated user's details | 200 OK |

The `/auth/me` endpoint requires a valid Bearer token in the Authorization header.

### 7.2 Authentication database
The authentication schema is located at:

`Prototype/docs/scrum108_schema.sql`

It creates the following tables:

- `users` â€“ registered user details and password hashes.

- `buildings` â€“ building records.

- `building_members` â€“ user membership and role information.

- `building_devices` â€“ devices associated with buildings.

It also adds a `building_id` relationship and index to the existing `control_settings` table.

The schema expects the `control_settings` table to exist before it is executed.

### 7.3 Authentication environment variables
Add the following settings to your local `Prototype/.env` file:

```dotenv

AUTH_DB_HOST=localhost

AUTH_DB_PORT=5436

AUTH_DB_NAME=scrum108_test_db

AUTH_DB_USER=postgres

AUTH_DB_PASSWORD=\<your_auth_database_password>

AUTH_SECRET_KEY=\<your_private_random_secret>

```

Use your own database credentials and generate a strong random JWT signing secret. Do not commit `.env` files or share secret values.

The port and database name above represent the local development configuration. Developers can use different values for their own PostgreSQL installations.

### 7.4 Create the authentication database
Create a PostgreSQL database for authentication, then execute the schema against it.

For example, using `psql`:

c87348d31fe21f580ffeab3f8440725126810b62

```powershell
.\run-local-ci.ps1
```

The script runs the same Python tests as GitHub Actions plus a building API
import smoke test, builds the API, Control Logic, Sensor Simulator, and
Actuator Simulator images, and starts the Docker Compose stack using the
current checkout. It then waits up to three minutes for
`GET /telemetry/?limit=1` to verify the API and database connection. Compose
health checks get up to three additional minutes to finish or recover; if any
remain unhealthy, the script prints service logs and health details. PostgreSQL
must be out of recovery before initialization starts, and the idempotent
database initialization retries transient failures up to three times.

The full run requires Docker Desktop, Python 3.12, `Prototype/.env`, and
`curl.exe`. The script
creates or repairs the repository `.venv` when needed. Do not commit
`Prototype/.env` or include its secret values in logs or screenshots.

To run the CI tests and build all five images without starting Compose:

```powershell
.\run-local-ci.ps1 -BuildOnly
```

The Compose services remain running after the script exits. Stop the stack
without deleting its named data volumes by running:

```powershell
docker compose --env-file Prototype/.env down
```

This script validates the local checkout and Compose application. It does not
deploy through Argo CD, publish images to GHCR, or push Git commits. GitHub's
image publishing and GitOps update jobs run only for the configured
main-branch workflow. For Argo CD setup and deployment verification, see the
following **GitOps Deployment Management with Argo CD** section.

## GitOps Deployment Management with Argo CD

### Goal and deployment flow

The deployment issue being addressed is that Argo CD repository synchronization
has been demonstrated, but a healthy end-to-end Kubernetes deployment has not
yet been verified. Earlier checks showed image-pull and application dependency
problems. This work configures Argo CD to follow Git, automates container
publishing and manifest updates, and verifies that the application reaches a
healthy state.

On a push to `main`, GitHub Actions runs the checks, builds the application
images, publishes commit-SHA tags to GHCR, and updates the API and control-logic
image references in the Kubernetes manifests. It then pushes a GitOps commit.
Argo CD watches the `k8s` path on `main`, detects that commit, and reconciles the
manifests to the cluster. Automatic sync applies the desired state; self-heal
corrects manual drift; pruning removes resources deleted from Git. GitHub
Actions does not need Kubernetes credentials.

**Branch behavior:** Each teammate can work on `<branch name>`, but the image
publishing and GitOps update jobs only run on `main`. Replace the placeholder
with the actual remote branch name, without angle brackets, when testing a
feature branch in a personal/local cluster. To test the full CI-to-deployment
flow, merge reviewed changes to `main` through the team's pull-request process.
Do not commit a personal branch name as the production Argo CD target revision.

The Application manifest is `k8s/argocd/application.yaml`. It targets `main`
and the `k8s` path. Main-branch workload namespaces can differ from feature
branch namespaces; use the namespace declared in the manifests being tested.
The local feature-branch test may change only the live Application in that
local cluster.

### Prerequisites

- Docker Desktop and kind, or another Kubernetes cluster, with a working
  `kubectl` context.
- Argo CD installed in the cluster and repository access configured. Public
  repositories do not need credentials; for a private repository configure a
  read-only Git credential in Argo CD, not in Git.
- Required runtime secrets and dependencies for the workloads in the selected
  manifests. The Compose services described in this file do not automatically
  become services in Kubernetes.
- GitHub Actions workflow-token write permission and branch rules that permit
  its GitOps commit to `main`. If policy disallows bot pushes, the workflow
  needs to create a reviewed pull request instead.


### Subtask 1 — Provision local Kubernetes and Argo CD

Create the cluster only if it does not already exist. Check the context before
installing Argo CD so it goes into the intended cluster:

```powershell
kind get clusters
# Run only if iot-gitops is not listed:
kind create cluster --name iot-gitops
kubectl config use-context kind-iot-gitops
kubectl config current-context
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl wait --for=condition=Available deployment/argocd-server -n argocd --timeout=300s
kubectl wait --for=condition=Available deployment/argocd-repo-server -n argocd --timeout=300s
kubectl get nodes -o wide
kubectl get pods -n argocd -o wide
```
=======
- `401` â€“ incorrect login credentials, missing token or invalid/expired token.

- `409` â€“ email address already registered.

- `422` â€“ request validation failed.
 c87348d31fe21f580ffeab3f8440725126810b62

**Expected:** The context is `kind-iot-gitops`, the node is Ready, and Argo CD
pods are Running with their containers ready. **Evidence:** Save the context,
node, and Argo CD pod output. **Recorded status:** The local kind cluster and
Argo CD pods were reported ready.


### Subtask 2 — Configure the Application and repository access
=======
# SCRUM-108 â€” Multi-Building Database Design and Migration Notes
 c87348d31fe21f580ffeab3f8440725126810b62

Apply the committed Application, which tracks `main`, then refresh and inspect
the resource state:

```powershell
kubectl apply -f k8s\argocd\application.yaml
kubectl annotate application iot-app -n argocd argocd.argoproj.io/refresh=hard --overwrite
kubectl get application iot-app -n argocd -o wide
kubectl describe application iot-app -n argocd
```

For local feature-branch testing, the branch must already exist remotely and
the desired changes must be pushed. Enter its name without the angle brackets:

```powershell
$branch = Read-Host "Enter <branch name>"
git ls-remote --heads origin $branch
```

If Git lists the branch, run `kubectl edit application iot-app -n argocd`,
change `spec.source.targetRevision` to the actual `<branch name>` (without
angle brackets), and save. Then refresh and inspect:

```powershell
kubectl annotate application iot-app -n argocd argocd.argoproj.io/refresh=hard --overwrite
kubectl get application iot-app -n argocd -o wide
kubectl describe application iot-app -n argocd
```

After feature-branch testing, edit the local Application's
`spec.source.targetRevision` back to `main` and refresh again. Branch changes
apply only to the local cluster. Because pruning is enabled, changing branches
can delete resources that are present only in the previous branch; check the
manifests before switching.

**Expected:** Argo CD can read and render the selected Git revision and reports
its sync status, health, revision, and resources. **Evidence:** Application
page or command output. **Recorded status:** Repository access and sync were
previously demonstrated on a feature branch; the observed inventory then
contained only the `iot-app` Namespace. Full workload health on `main` remains
to be verified.

Open the Argo CD UI in one PowerShell window:


```powershell
kubectl port-forward svc/argocd-server -n argocd 8080:443
```
=======
# Local Kubernetes Deployment with kind and Headlamp

This section describes the local Kubernetes deployment for the complete IoT stack. It uses [kind-config.yaml](kind-config.yaml) to create a kind cluster and the manifests under `k8s/` to deploy the application.

## Prerequisites

Install and start Docker Desktop, kind, kubectl, and Helm. The local PostgreSQL instance must be reachable on host port `5434`; Kubernetes containers use `host.docker.internal` to reach PostgreSQL on Windows.

## Create and deploy

From the project root:

```powershell
kind create cluster --name devops --config .\kind-config.yaml
kubectl config use-context kind-devops
kubectl get nodes
kubectl apply -k .\k8s
kubectl get pods --namespace devops
```

The control-plane and worker nodes should report `Ready`. Long-running services should report `Running`; the PostgreSQL schema, Kafka topic, and MQTT connector Jobs should report `Complete`.

## Open Headlamp

Port `4466` may be occupied by the Windows Headlamp application, so use port `4467`:

```powershell
kubectl port-forward --context kind-devops `
  --namespace headlamp `
  service/headlamp 4467:80
```

Open <http://127.0.0.1:4467>.

## Open and verify the Control API

Run this in a separate terminal:

```powershell
kubectl port-forward --context kind-devops `
  --namespace devops `
  service/control-api 8001:8000
```

Open <http://127.0.0.1:8001/> or verify the health endpoint:

```powershell
Invoke-WebRequest http://127.0.0.1:8001/ |
  Select-Object StatusCode, Content
```

The expected response is HTTP `200` with `{"status":"ok"}`.

## Verify Kafka Connect and telemetry

```powershell
$connectPod = kubectl get pod `
  --context kind-devops `
  --namespace devops `
  -l app.kubernetes.io/name=kafka-connect `
  -o jsonpath="{.items[0].metadata.name}"

kubectl exec --context kind-devops --namespace devops $connectPod -- `
  curl -s http://localhost:8083/connectors/mqtt-source/status

kubectl logs --context kind-devops --namespace devops `
  deployment/telemetry-consumer --tail=30
```

The connector and task should report `RUNNING`. Successful telemetry processing includes messages such as `Inserted telemetry record`.

## Kubernetes manifest inventory

- `kind-config.yaml` â€” kind cluster definition
- `k8s/namespaces.yaml` â€” application namespaces
- `k8s/headlamp.yaml` â€” Headlamp deployment and access
- `k8s/control-api.yaml` â€” FastAPI service
- `k8s/postgres-schema.yaml` â€” local PostgreSQL schema initialization
- `k8s/mosquitto.yaml` â€” MQTT broker
- `k8s/iot-simulators.yaml` â€” sensor and actuator simulators
- `k8s/kafka.yaml` â€” Kafka broker
- `k8s/kafka-topics.yaml` â€” Kafka topic initialization
- `k8s/kafka-connect.yaml` â€” Kafka Connect runtime
- `k8s/mqtt-source-connector.yaml` â€” MQTT-to-Kafka connector
- `k8s/control-logic.yaml` â€” control worker
- `k8s/kafka-mqtt-bridge.yaml` â€” Kafka-to-MQTT actuator bridge
- `k8s/telemetry-consumer.yaml` â€” Kafka-to-PostgreSQL consumer
- `k8s/kustomization.yaml` â€” complete deployment entrypoint

## Troubleshooting and limitations

- If port `8001` or `4467` is already in use, choose another local port.
- Inspect failures with `kubectl describe pod <pod-name> -n devops` and `kubectl logs <pod-name> -n devops`.
- Validate the bundle without changing resources:

```powershell
kubectl kustomize .\k8s | `
  kubectl apply --dry-run=server -f - `
  --context kind-devops
```

This kind deployment is for local development. Kafka uses ephemeral storage, MQTT allows anonymous access, and Headlamp uses broad local-cluster permissions. These settings require hardening before production use.

## Centralised application configuration and secrets

The development ConfigMap is defined in `k8s/app-config.yaml`. It contains non-sensitive database endpoints and names, Kafka and MQTT settings, and service options. Workloads consume this shared configuration through `envFrom.configMapRef`.

Database passwords and the JWT signing key are not stored in Kubernetes manifests. The tracked `k8s/secrets.env.example` contains placeholders only. Create the local, ignored credentials file and replace every placeholder with the appropriate value obtained through your approved secure channel:

```powershell
Copy-Item .\k8s\secrets.env.example .\k8s\secrets.env
notepad .\k8s\secrets.env
```

The local file is excluded by `.gitignore`. Do not paste credentials into chat, screenshots, manifests, or Git. Create or update the Kubernetes Secret without printing its values:

```powershell
kubectl create secret generic iot-app-secrets `
  --namespace devops `
  --from-env-file=.\k8s\secrets.env `
  --dry-run=client -o yaml |
  kubectl apply -f - --context kind-devops
```

Create this Secret before applying the development Kustomize bundle. When migrating from the previous `control-api-env` Secret, retain it until the new deployments have rolled out successfully.

The `k8s-prod/` Kustomize overlay applies Docker Hub images and a separate production ConfigMap patch. Replace all `REPLACE_WITH_PRODUCTION_*` values in `k8s-prod/app-config-patch.yaml` with the production database endpoints, database names, and database usernames before deploying. Apply this overlay to the production Kubernetes contextâ€”not the kind development contextâ€”and provision a separate `iot-app-secrets` Secret there using the approved production secret-management process. Never copy development credentials into production.

Before production, coordinate database credential rotation with the database administrator. Rotate the database credentials at the database, update the corresponding entries in the secure secret source, apply the new Kubernetes Secret, and restart affected workloads. Do not rotate credentials on a shared database without an approved maintenance plan.

API, control-worker, and telemetry-consumer startup validates required settings and reports missing environment variable names without showing their values. If a ConfigMap or required Secret key is absent, Kubernetes will also show a configuration error on the affected pod:

```powershell
kubectl get pods --namespace devops --context kind-devops
kubectl describe pod <pod-name> --namespace devops --context kind-devops
kubectl logs deployment/control-api --namespace devops --context kind-devops
```

The Secret contains only credential fields; workloads receive only the Secret keys they require. Check Secret metadata without displaying values:

```powershell
kubectl describe secret iot-app-secrets --namespace devops --context kind-devops
```

### Deploy the development configuration

Before applying updated manifests, remove completed one-off Jobs whose pod templates have changed:

```powershell
kubectl delete job kafka-topics mqtt-source-connector sensor-simulator postgres-schema `
  --namespace devops --context kind-devops --ignore-not-found
kubectl apply -k .\k8s --context kind-devops
kubectl rollout status deployment/control-api --namespace devops --context kind-devops
kubectl rollout status deployment/control-logic --namespace devops --context kind-devops
kubectl rollout status deployment/telemetry-consumer --namespace devops --context kind-devops
```

After confirming the new pods are healthy and no workloads use the old Secret, remove it:

```powershell
kubectl delete secret control-api-env --namespace devops --context kind-devops
```

## Build and publish application images to Docker Hub

The GitHub Actions workflow at `.github/workflows/publish-images.yml` builds the API, sensor, actuator, control logic, Kafka/MQTT bridge, Kafka Connect, and dashboard images. Pull requests build images without publishing them. Pushes to `main` and version tags beginning with `v` publish images to Docker Hub with commit-SHA tags; the default branch also receives the `latest` tag.

Before enabling publishing:

1. Create a Docker Hub access token with read and write permissions.
2. In the GitHub repository, open **Settings â†’ Secrets and variables â†’ Actions** and add the token as the repository secret `DOCKERHUB_TOKEN`.
3. Ensure the corresponding Docker Hub image repositories are public, as intended for this project.

Do not commit the access token or add it to a workflow file. The workflow publishes under the `daniils06` Docker Hub namespace.

The Prototype Docker build context excludes the local `data/` directory and environment files. The sensor image uses the small synthetic fixture at `Prototype/simulator_samples/public_sensor_readings.csv`; it does not package the local telemetry dataset.

After the workflow successfully publishes images, render the Docker Hub Kubernetes configuration with:

```powershell
kubectl kustomize .\k8s-dockerhub
```

The `k8s-dockerhub/kustomization.yaml` overlay rewrites the project image names to `docker.io/daniils06/*`. It currently selects `latest` for a simple smoke test; for a repeatable deployment, replace those tags with the matching `sha-<commit>` tags from the successful workflow run. When switching an existing cluster from the local-image configuration, delete the completed one-off Jobs first because Kubernetes does not allow changing their pod templates:

```powershell
kubectl delete job sensor-simulator kafka-topics mqtt-source-connector postgres-schema `
  --namespace devops --context kind-devops
```

Apply the overlay only after all referenced images have been published and the required Kubernetes Secrets exist:

```powershell
kubectl apply -k .\k8s-dockerhub --context kind-devops
```

# SCRUM-122 â€” Multi-Building Control Isolation Test Evidence
 c87348d31fe21f580ffeab3f8440725126810b62

Then open `https://localhost:8080`. If the initial admin password is still
available, retrieve it locally (do not include it in screenshots or Jira):

```powershell
$encodedPassword = kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}"
[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($encodedPassword))
```

Before syncing workloads, create the runtime Secrets required by the selected
manifests in their target namespace. Keep credentials out of Git and avoid
including secret values in saved terminal output.

### Subtask 3 — Automate image publishing and GitOps updates

This main-only automation is not tested by pushing to `<branch name>`. After
the reviewed changes reach `main`, list recent workflow runs and inspect the
run associated with the merged change:

```powershell
gh run list --workflow ci.yml --branch main --limit 5
$runId = Read-Host "Enter the Actions run ID"
gh run view $runId
gh run view $runId --log
```


Confirm the Python checks, image builds, and **Update GitOps image tags** job
succeeded. Then verify that the API and control-logic image references in the
latest `main` contain the built commit SHA:

```powershell
$sha = gh run view $runId --json headSha --jq .headSha
git fetch origin main
git show origin/main:k8s/control-api.yaml | Select-String "image:.*$sha"
git show origin/main:k8s/control-logic.yaml | Select-String "image:.*$sha"
git log -1 --oneline origin/main
```

**Expected:** GHCR images are published with the source commit SHA, both
manifest references are updated, and `main` contains the GitOps update commit.
If the updater cannot push, check Actions token permissions and branch rules.
**Evidence:** Successful Actions run, updated image references, and GitOps
commit. **Recorded status:** A successful main-branch publishing and update
run has not yet been evidenced.

### Subtask 4 — Validate deployment health and visibility

Check the Application, resources, and rollout status. Substitute the workload
namespace if it differs from `devops` in the manifests being tested:

```powershell
kubectl get application iot-app -n argocd -o wide
kubectl describe application iot-app -n argocd
kubectl get deployments,pods,services -n devops
kubectl rollout status deployment/control-api -n devops --timeout=180s
kubectl rollout status deployment/control-logic -n devops --timeout=180s
```

If a pod is unhealthy, inspect its events:

```powershell
kubectl get pods -n devops
$pod = Read-Host "Enter the unhealthy pod name"
kubectl describe pod $pod -n devops
```

Forward the API in one terminal and request its endpoint from another:

```powershell
kubectl port-forward service/control-api -n devops 8000:8000
```

```powershell
Invoke-WebRequest http://localhost:8000/telemetry/
```

**Expected:** Argo CD reports `Synced` and `Healthy`, both rollouts complete,
and the endpoint returns successfully. `ImagePullBackOff` indicates image
availability or pull access still needs attention; missing dependencies or
secrets can also prevent readiness. **Evidence:** Application status, rollout
output, and API response. **Recorded status:** Workload health and the API
response are still pending successful runtime checks.

### Jira-ready summary

**Title:** Implement and verify GitOps deployments with Argo CD

**Description:** Argo CD repository synchronization has been demonstrated, but
the application has not yet passed end-to-end deployment health checks. The
work configures a local Kubernetes/Argo CD environment, connects the
Application to Git, automates GHCR image publishing and manifest updates on
`main`, and verifies workload health and API availability. Feature branches
can be tested locally using `<branch name>`, but only a reviewed merge to
`main` activates the complete image-publishing and GitOps workflow.

**Acceptance:** A successful main-branch workflow publishes images and updates
their manifest references; Argo CD reconciles the GitOps commit; required
workloads become healthy; and the API responds. Capture command output or
screenshots for each completed subtask. Never include tokens, passwords,
kubeconfig contents, or secret values in Jira.
=======
**Limitations and outstanding work:** Database settings and connections were mocked; MQTT publishing was not tested with a live broker; device-building mappings were mocked. Live persistence, cross-building update isolation and complete frontend/authentication/PostgreSQL/MQTT end-to-end behaviour remained unverified. The original report noted that SCRUM-121 disabled the legacy control-settings endpoints and that the frontend required migration. The team still needed to agree the admin-only update policy. Thus the four PASS results establish **logic isolation under mocks only**, not production-ready multi-building isolation.

---

## ControlDB Containerization â€” SCRUM-104

### Overview

The Control Settings Database (ControlDB) stores user-configurable temperature, humidity and light settings.

The Control API saves settings to ControlDB, and the Control Logic reads those settings to make actuator decisions.

ControlDB is separate from the telemetry database used for sensor data.

### Database Configuration

- Docker service: `control-db`
- Database: `control_settings_db`
- Table: `control_settings`
- PostgreSQL version: 17
- Docker image: `ghcr.io/baosystems/postgis:17-3.5`
- Windows connection: `localhost:5435`
- Docker connection: `control-db:5432`
- Persistent volume: `controldb-data`

The PostGIS image is currently used because the official PostgreSQL image could not be downloaded during local testing.

### Environment Setup

Create a `.env` file in the project root using `.env.example` as a template.

Set the following variable:

```dotenv
CONTROL_DB_PASSWORD=your_local_control_db_password
```

Do not commit `.env` or actual database passwords to GitHub.

### Start ControlDB

The persistent volume is currently configured as an external Docker volume.

Create it before starting ControlDB for the first time:

```powershell
docker volume create controldb-data
```

Validate the Docker Compose configuration:

```powershell
docker compose config --quiet
```

Start ControlDB:

```powershell
docker compose up -d control-db
```

Check that the container is healthy:

```powershell
docker compose ps control-db
```

### Automatic Database Initialization

The file `Prototype/control_settings_docker.sql` is mounted into `/docker-entrypoint-initdb.d/`.

When PostgreSQL initializes an empty data directory, the script automatically creates the `control_settings` table and inserts the default settings:

- Temperature threshold: 25
- Humidity threshold: 70
- Light enabled: true

The script does not overwrite existing settings when rerun.

### Verify the Database

Run:

```powershell
docker compose exec control-db psql -U postgres -d control_settings_db -c "SELECT id, temperature_threshold, humidity_threshold, light_enabled FROM control_settings;"
```

This displays the saved settings.

### Data Persistence

ControlDB stores its PostgreSQL data in the named Docker volume `controldb-data`.

The database was tested successfully after:

- Restarting the container.
- Recreating the container.
- Updating the temperature threshold from 25 to 28.

The updated setting remained saved after both tests.

Do not use `docker compose down -v` or delete the `controldb-data` volume unless you intentionally want to remove stored database data.

### Integration

The Control API and Control Logic use these Docker network connection details:

```dotenv
CONTROL_DB_HOST=control-db
CONTROL_DB_PORT=5432
CONTROL_DB_NAME=control_settings_db
CONTROL_DB_USER=postgres
```

The ControlDB password is supplied separately through `CONTROL_DB_PASSWORD`.

The telemetry database remains separate and uses its own connection settings.

Full end-to-end integration should be retested after all group services are running together.

### Stop ControlDB

```powershell
docker compose stop control-db
```

This stops PostgreSQL without deleting its persistent volume.

## Final integration and acceptance tests

The `Build and publish Docker images` GitHub Actions workflow runs two required
checks before it builds or publishes images:

- `python-tests` runs the existing control-logic and analytics checks plus the
  SCRUM-163 API integration flow against a disposable PostgreSQL 17 database.
  The integration setup refuses to run unless all application connections use
  the dedicated `controldb_combined_test` database.
- `compose-acceptance` builds and starts an isolated dashboard, API, PostgreSQL,
  Kafka, Kafka Connect, and MQTT stack with test-only credentials. It registers
  the MQTT source connector, injects a test sensor message, and verifies that
  telemetry is persisted and a building-scoped actuator command returns through
  Kafka and MQTT. It also checks the dashboard page, health endpoint, API proxy,
  and database-backed telemetry endpoint. Its Compose override uses isolated
  volumes, which the job removes after the check.

The image build/publish job depends on both checks. Pull requests run tests and
build images without publishing. Pushes to `main` and version tags publish only
after both checks pass. The integration database password and JWT key are
disposable values; never replace them with application or production
credentials.

### Run the Python and API integration checks locally

These commands use a separate PostgreSQL container and database. Do not point
the test environment variables at a development or production database.

```powershell
docker run --rm -d --name iot-acceptance-postgres `
  -e POSTGRES_DB=controldb_combined_test `
  -e POSTGRES_USER=postgres `
  -e POSTGRES_PASSWORD=acceptance-only-password `
  -p 127.0.0.1::5432 `
  postgres:17-alpine

$testDbPort = (docker port iot-acceptance-postgres 5432/tcp).Split(":")[-1]
py -3.12 -m pip install -r Prototype\requirements-test.txt
```

Wait until PostgreSQL is ready:

```powershell
do {
  docker exec iot-acceptance-postgres pg_isready -U postgres -d controldb_combined_test
  if ($LASTEXITCODE -ne 0) { Start-Sleep -Seconds 2 }
} while ($LASTEXITCODE -ne 0)
```

Set test-only connection values and run the checks:

```powershell
$env:TEST_DB_HOST = "127.0.0.1"
$env:TEST_DB_PORT = "$testDbPort"
$env:TEST_DB_NAME = "controldb_combined_test"
$env:TEST_DB_USER = "postgres"
$env:TEST_DB_PASSWORD = "acceptance-only-password"
$env:DB_HOST = $env:TEST_DB_HOST
$env:DB_PORT = $env:TEST_DB_PORT
$env:DB_NAME = $env:TEST_DB_NAME
$env:DB_USER = $env:TEST_DB_USER
$env:DB_PASSWORD = $env:TEST_DB_PASSWORD
$env:CONTROL_DB_HOST = $env:TEST_DB_HOST
$env:CONTROL_DB_PORT = $env:TEST_DB_PORT
$env:CONTROL_DB_NAME = $env:TEST_DB_NAME
$env:CONTROL_DB_USER = $env:TEST_DB_USER
$env:CONTROL_DB_PASSWORD = $env:TEST_DB_PASSWORD
$env:AUTH_DB_HOST = $env:TEST_DB_HOST
$env:AUTH_DB_PORT = $env:TEST_DB_PORT
$env:AUTH_DB_NAME = $env:TEST_DB_NAME
$env:AUTH_DB_USER = $env:TEST_DB_USER
$env:AUTH_DB_PASSWORD = $env:TEST_DB_PASSWORD
$env:AUTH_SECRET_KEY = "acceptance-only-signing-key-not-for-production"

py -3.12 Prototype\scripts\prepare_test_database.py
Push-Location Prototype
py -3.12 test_control_logic.py
py -3.12 test_sensor_analytics.py
py -3.12 test_scrum163_integration.py
Pop-Location
```

After the checks finish, remove only the named test container:

```powershell
docker stop iot-acceptance-postgres
```

### Run the containerized dashboard/API acceptance check locally

Use test-only credentials; this Compose override creates project-scoped
PostgreSQL and Grafana volumes rather than using the normal development data
volumes. Only the dashboard port is published to the host; its API and database
dependencies remain available over the private Compose network.

```powershell
$env:DB_PASSWORD = "acceptance-only-password"
$env:CONTROL_DB_PASSWORD = "acceptance-only-password"
$env:AUTH_SECRET_KEY = "acceptance-only-signing-key-not-for-production"
$env:GF_DATASOURCE_PASSWORD = "acceptance-only-password"
$env:ACCEPTANCE_BASE_URL = "http://127.0.0.1:18082"

docker compose -p iot-acceptance-local `
  -f docker-compose.yml `
  -f docker-compose.acceptance.yml `
  up -d --build control-ui control-logic telemetry-consumer `
  kafka-mqtt-bridge actuator-simulator kafka-connect

docker compose -p iot-acceptance-local `
  -f docker-compose.yml `
  -f docker-compose.acceptance.yml `
  cp connector-config.json control-api:/tmp/connector-config.json

docker compose -p iot-acceptance-local `
  -f docker-compose.yml `
  -f docker-compose.acceptance.yml `
  cp Prototype\scripts\system_acceptance.py control-api:/tmp/system_acceptance.py

docker compose -p iot-acceptance-local `
  -f docker-compose.yml `
  -f docker-compose.acceptance.yml `
  exec -T control-api python /tmp/system_acceptance.py

py -3.12 Prototype\scripts\acceptance_smoke.py

docker compose -p iot-acceptance-local `
  -f docker-compose.yml `
  -f docker-compose.acceptance.yml `
  down --volumes --remove-orphans
```

The system test prints `PASS` lines for the seeded test building, running MQTT
source connector, telemetry reaching PostgreSQL, and the actuator command
completing the Kafka/MQTT route. The smoke check prints `PASS` lines for the
dashboard page, health endpoint, API proxy, and telemetry query. The Compose
teardown removes only the `iot-acceptance-local` stack and its isolated volumes.

### Jira evidence

Capture screenshots from the completed GitHub Actions run showing:

1. The `python-tests` job passing, including all three test scripts.
2. The `compose-acceptance` job passing the sensor-to-actuator and
   dashboard/API/database checks.
3. The downstream image build/publish job starting only after both required
   checks pass (for a publishing run, show its successful completion as well).

For pull-request evidence, show the successful tests/build and confirm that no
Docker Hub login or image push ran. Do not include passwords, tokens, or Secret
values in screenshots.
======= c87348d31fe21f580ffeab3f8440725126810b62
Jo
