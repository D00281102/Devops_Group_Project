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

> **Purpose:** Docker Compose setup, MQTT/Kafka integration, control API, authentication, database design and multi-building test evidence. For Windows/Python manual development see [`local-setup.md`](local-setup.md).
>
> **Version note:** This guide preserves work from different development dates. Historical configuration must be checked against the current `docker-compose.yml`, API routes and SQL schema. Do not commit `.env` files, passwords or JWT signing secrets.

## Quick navigation

- Historical hybrid Windows/Docker Kafka startup: **Start the Kafka Services Automatically**
- Containerised sensor, broker, control logic and actuator: **Dockerised IoT Control System**
- Control API service: **Control API**
- Registration, login and JWT: **User Authentication API (SCRUM-140)**
- Proposed database structure and migration safety: **SCRUM-108**
- Mocked multi-building isolation results and limitations: **SCRUM-122**

This guide covers the project's Docker Compose setup, including Kafka, Kafka Connect, Kafka UI, Mosquitto MQTT, the Sensor Simulator, Control Logic, Actuator Simulator and Grafana.

**Note:** The original Kafka setup instructions below describe the earlier Windows-based configuration, where Mosquitto and the Sensor Simulator ran outside Docker. These instructions are retained for reference and may not match the current Compose configuration.

For the current containerised Sensor Simulator, Control Logic, Actuator Simulator and Mosquitto setup, see **Dockerised IoT Control System â€” SCRUM-102** further down this document.

For the original manual Windows setup, see [local-setup.md](local-setup.md).

## Architecture
```text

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

```

## Prerequisites
Install and start:

- Docker Desktop

- Python 3

- Eclipse Mosquitto installed at `C:\Program Files\mosquitto`

- Apache Kafka tools installed at `C:\kafka`

Mosquitto does not need to be started manually. The project startup script starts it automatically using the configuration file at:

```text

Prototype/mosquitto.conf

```

The dataset must be located at:

```text

Prototype/data/iot_telemetry_data.csv

```

Install the Python dependency:

```powershell

py -m pip install -r Prototype/requirements.txt

```

## Network Addresses
Windows applications use the ports:

```text

Kafka: localhost:9092

MQTT: localhost:1883

Kafka Connect REST API: localhost:8083

Kafka UI: http://localhost:8080

```

Docker containers use these internal addresses:

```text

Kafka: kafka:9093

MQTT from Kafka Connect: host.docker.internal:1883

```

Kafka UI is configured to use `kafka:9093` in `docker-compose.yml`.

## Start the Kafka Services Automatically
From the project root:

The startup script automatically starts Mosquitto, Kafka, Kafka UI, Kafka Connect, the Kafka topic, the MQTT connector, and the Kafka consumer. Mosquitto uses the project's `Prototype/mosquitto.conf` configuration so that Kafka Connect running in Docker can connect to the MQTT broker.

Run it from the project root:

```powershell

Set-Location "C:\Devops_Group_Project" (This is to set your directory)

py .\Prototype\scripts\start_kafka.py

```

Check the containers:

```powershell

docker compose ps

```

Follow Kafka logs if needed:

```powershell

docker compose logs -f kafka

```

Verify that Kafka is reachable from Windows:

```powershell

Test-NetConnection localhost -Port 9092

```

The result should contain:

```text

TcpTestSucceeded : True

```

Open Kafka UI at:

```text

http://localhost:8080

```

The script waits for Kafka before creating `sensor-telemetry`. It also waits for Kafka Connect before registering the MQTT source connector.

Check the running services:

```powershell

docker compose ps

```

Check Kafka Connect:

```powershell

Invoke-RestMethod http://localhost:8083/

```

Check that the MQTT connector is loaded:

```powershell

Invoke-RestMethod http://localhost:8083/connector-plugins

```

The response should show:

```text

io.confluent.connect.mqtt.MqttSourceConnector

```

Check the connector status:

```powershell

Invoke-RestMethod http://localhost:8083/connectors/mqtt-source/status

```

The connector and task should both report `RUNNING`.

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

The sensor currently uses `localhost:1883`, which is correct because Mosquitto is running on Windows.

## View Data in Kafka UI
1. Open `http://localhost:8080`.

2. Select the `local` cluster.

3. Open the `sensor-telemetry` topic.

4. Select the `Messages` tab.

5. Set the value format to `String` or `UTF-8`.

6. Refresh the messages.

The topic should contain the JSON sensor records.

## Stop the Setup
Stop the Windows processes with `Ctrl+C`, then stop Docker services:

```powershell

docker compose down

```

Do not use `docker compose down -v` unless you intentionally want to remove Docker volumes and stored Kafka data.

## Previous Setup Scope (Historical)
The current Compose file containerizes Kafka and Kafka UI only. A fully containerized setup would also need Compose services for Mosquitto, Kafka Connect, the MQTT connector plugin, the sensor, and the Kafka consumer.

## Dockerised IoT Control System â€” 21/10/26 updated
### Overview
The IoT control components have been containerised using Docker Compose. The system reads sensor data from a CSV file, publishes readings through MQTT, evaluates configurable control rules and sends commands to an actuator simulator.

The relevant services are:

- `mosquitto` â€” MQTT broker

- `sensor-simulator` â€” publishes CSV sensor readings

- `control-logic` â€” processes sensor readings and applies PostgreSQL control settings

- `actuator-simulator` â€” receives and simulates actuator commands

### MQTT Topics
| Topic | Purpose |

|---|---|

| `sensors/telemetry` | Sensor readings published by the Sensor Simulator |

| `actuators/commands` | Commands published by Control Logic |

All three Python services connect to the Docker MQTT broker using `mosquitto:1883`.

### Starting the Containers
Open PowerShell in the project root directory.

Ensure Docker Desktop is running and the required local PostgreSQL databases are accessible.

Create a local `.env` file containing the required database password:

```dotenv

DB_PASSWORD=your_local_postgresql_password

```

Do not commit `.env` files or database passwords to Git.

Build and start the four IoT services:

```powershell

docker compose up -d --build mosquitto control-logic actuator-simulator

```

Start or replay the Sensor Simulator:

```powershell

docker compose up -d --force-recreate sensor-simulator

```

Check container status:

```powershell

docker compose ps

```

### PostgreSQL Configuration
Control Logic currently connects to PostgreSQL running on the host machine.

The Docker Compose configuration uses:

| Variable | Current value |

|---|---|

| `DB_HOST` | `host.docker.internal` |

| `DB_PORT` | `5434` |

| `DB_NAME` | `postgres` by default |

| `CONTROL_DB_HOST` | `host.docker.internal` |

| `CONTROL_DB_PORT` | `5434` |

| `CONTROL_DB_NAME` | `control_settings_db` by default |

The actual database names and credentials must match the local PostgreSQL setup.

Control settings are retrieved from the `control_settings` table, including:

- `temperature_threshold`

- `humidity_threshold`

- `light_enabled`

The Control Logic uses these saved values to determine which actuator commands to publish.

**Group integration note:** When Simon's PostgreSQL container is integrated, the database hostnames, ports and service dependencies will need to be updated and retested.

### Testing the Sensor-to-Actuator Flow
Check that the Sensor Simulator publishes CSV readings:

```powershell

docker compose logs --tail=50 sensor-simulator

```

Check that Control Logic receives sensor readings and publishes commands:

```powershell

docker compose logs --tail=100 control-logic

```

Check that the Actuator Simulator receives commands:

```powershell

docker compose logs --tail=50 actuator-simulator

```

The expected flow is:

```text

Data_Sensor.py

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

1. Replace the current host-based PostgreSQL connections when the database container is available.

2. Verify that Kafka Connect uses the Docker Mosquitto broker instead of the old Windows broker.

3. Remove or replace the Windows-specific Kafka Connect plugin path for deployment on other machines.

4. Confirm that all services start correctly using the group's final Docker Compose configuration.

5. Retest the complete sensor, Kafka, database, control and actuator flow after the group components are integrated.

### Stopping the Services
Stop the IoT components without removing the rest of the group's running services:

```powershell

docker compose stop sensor-simulator control-logic actuator-simulator mosquitto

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

docker compose config --quiet

docker compose up -d --build control-api

```

Check the service status:

```powershell

docker compose ps control-api

```

View the API logs if needed:

```powershell

docker compose logs --tail=50 control-api

```

### Access the API
Once the service is running, open the interactive API documentation:

`http://localhost:8000/docs`

### Stop the Control API
To stop only the Control API:

```powershell

docker compose stop control-api

```

To rebuild and restart it after code changes:

```powershell

docker compose up -d --build control-api

```

### Troubleshooting
- If the container does not start, check the logs using `docker compose logs control-api`.

- If port 8000 is already in use, check for another service using that port.

- If the API cannot connect to the database, check the `.env` settings and confirm that the database service or configured database host is reachable.

- If the Compose configuration is invalid, run `docker compose config` to display the resolved configuration and look for errors.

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

```powershell

createdb -U postgres -h localhost -p 5436 scrum108_test_db

```

The database must also have the existing `control_settings` table before applying the complete schema.

From the `Prototype` directory, apply the schema:

```powershell

psql -U postgres -h localhost -p 5436 -d scrum108_test_db -f docs/scrum108_schema.sql

```

If the database or required table already exists, check the existing setup before running the schema.

### 7.5 Password security and JWT authentication
- Passwords are hashed using Argon2id before being stored.

- Plain-text passwords are not stored in the users table.

- Successful login returns a JWT access token.

- Tokens use HS256 signing and expire after 30 minutes.

- Protected requests must include:

```http

Authorization: Bearer \<your_access_token>

```

### 7.6 Testing authentication
Use Swagger UI:

`http://127.0.0.1:8000/docs`

Test the endpoints in this order:

1. Register a user using `POST /auth/register`.

2. Log in using `POST /auth/login`.

3. Copy the returned access token.

4. Select **Authorize** in Swagger and enter the Bearer token.

5. Call `GET /auth/me` to retrieve the authenticated user's profile.

Expected error responses include:

- `401` â€“ incorrect login credentials, missing token or invalid/expired token.

- `409` â€“ email address already registered.

- `422` â€“ request validation failed.

---

# SCRUM-108 â€” Multi-Building Database Design and Migration Notes

*Historical design and isolated-test evidence. This is not proof of deployment to the team's shared ControlDB.*

The design extends `control_settings_db` while leaving the telemetry database separate. The original proposed entities were:

| Table | Fields and purpose |
|---|---|
| `users` | `user_id` primary key, `full_name`, unique `email`, `password_hash`, `created_at` |
| `buildings` | `building_id` primary key, `building_name`, unique `building_code`, `created_by`, `created_at` |
| `building_members` | `membership_id` primary key, `user_id`, `building_id`, `role` (`admin`/`member`), `status` (`pending`/`approved`/`rejected`), `joined_at` |
| `control_settings` | Existing control settings extended with a building-specific `building_id` foreign key |
| `building_devices` | Proposed mapping between device identifiers and building IDs |

A user can belong to several buildings; each building can have several users. The building creator should automatically be its admin. A user can request membership using the building code; an administrator approves or rejects the request. Only approved members should access a building's data. These are design requirements and must be enforced in the API, not assumed from the database tables alone.

## Original implementation investigation

At the time of SCRUM-108, `GET /control-settings` and `PUT /control-settings` used the global `control_settings` record `WHERE id = 1`. `Control_Logic.py` also retrieved settings with `get_control_settings()` against `id = 1`, so the automated controls shared a single threshold set. The control model contained `temperature_threshold`, `humidity_threshold`, `light_enabled` and `updated_at`. The telemetry API exposed GET, POST, PUT and DELETE operations with fields `records`, `ts`, `device`, `co`, `humidity`, `light`, `lpg`, `motion`, `smoke` and `temp`, but had no `building_id`. The `device` field was the available identifier for building-to-sensor mapping.

## Isolated schema test and migration safety

The proposed schema was created and tested in a separate PostgreSQL Docker test database. The tests covered users, buildings, membership relationships, per-building settings and database constraints. The original global settings row was preserved with `building_id = NULL`, while Building A and Building B received separate records. At the time of the SCRUM-108 report, **the team's shared ControlDB and telemetry database had not been modified**.

The SQL migration source remains at `Prototype/docs/scrum108_schema.sql` (a SQL file, not an extra Markdown document). It depends on the existing `control_settings` table, so initialise that table before running the migration. Before applying to shared infrastructure: back up the database; preserve existing telemetry and initialisation; review primary/foreign keys and unique constraints; store only hashed passwords; verify membership and building-scoped API access; map sensors to buildings; and test the new control logic before retiring global `id = 1` behaviour. The later authentication documentation above describes a separate subsequent implementation and does not retroactively change the SCRUM-108 test status.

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

**Test date:** 2 November 2026. **Branch:** `liam/multi-building-control`. **Code under test:** `Prototype/Control_Logic.py`. **Method:** in-process Python tests using mocked PostgreSQL connections, MQTT clients and building mappings. These were *mocked isolation tests*, not a live end-to-end deployment test.

Both simulated buildings received the same input (`temp = 28`, `humidity = 75`, `light = true`) but had different settings:

| Setting | House 1 | House 2 |
|---|---|---|
| `building_id` | 1 | 2 |
| Temperature threshold | 25 C | 30 C |
| Humidity threshold | 70% | 80% |
| Light enabled | `true` | `false` |
| Expected commands | Fan ON, Dehumidifier ON, Light ON | None |

| Test | Expected and observed outcome | Result |
|---|---|---|
| Control decision isolation | House 1 generated all three commands; House 2 generated none | PASS |
| MQTT command isolation | Building-specific topics and `building_id` in JSON payloads verified with mocked MQTT client | PASS |
| Sensor-to-actuator flow | House 1 produced three commands on its topic, House 2 none, with mocked mappings/settings | PASS |
| Database settings retrieval | SQL settings queries used `building_id = 1` and `building_id = 2` and returned distinct mocked thresholds | PASS |

The building-specific command topics verified were `buildings/1/actuators/commands` and `buildings/2/actuators/commands`. Evidence screenshot names recorded for Jira:

- `SCRUM-122-Control-Isolation.png`
- `SCRUM-122-MQTT-Isolation.png`
- `SCRUM-122-End-to-End-Isolation.png`
- `SCRUM-122-Database-Isolation.png`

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
