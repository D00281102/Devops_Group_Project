

\# SCRUM-197 — Technical Architecture and Deployment Documentation



\## 1. Introduction



This document describes the technical architecture, containerised services, deployment process, CI/CD pipeline, monitoring, troubleshooting and recovery procedures for the DevOps Group Project.



The project implements a containerised IoT monitoring and control system. It processes sensor readings from buildings, stores telemetry and control settings, and supports automated actuator decisions.



The system uses Docker Compose for local integration and Kubernetes for container orchestration.



This document reflects the reviewed project configurations and previously recorded tests. Historical development environments and unverified deployment features are identified separately.



\## 2. Technology Stack



| Technology | Purpose |

|---|---|

| Python | Application services and simulators |

| FastAPI | Control API and application endpoints |

| PostgreSQL / PostGIS | Control settings, authentication and telemetry storage |

| Mosquitto MQTT | Sensor and actuator messaging |

| Apache Kafka | Event streaming |

| Kafka Connect | Connector integration |

| Docker / Docker Compose | Containerisation and local deployment |

| Kubernetes | Container orchestration |

| KinD | Local Kubernetes development |

| Kustomize | Kubernetes manifest management |

| Traefik ingress class | Configured API ingress routing |

| GitHub Actions | Automated container image builds |

| Docker Hub | Container image registry |

| Prometheus | Metrics collection and alert evaluation |

| Grafana | Monitoring dashboards |

| Fluent Bit | Centralised log collection |

| Elasticsearch | Log storage and searching |

| Kibana | Log investigation |



\## 3. System Architecture



\### 3.1 Architecture Overview



The application consists of sensor simulators, messaging services, backend processing components, databases, an API and a dashboard.



The system also includes separate monitoring and logging services.



\### 3.2 Logical Architecture Diagram



```text

&#x20;             IoT SENSOR SIMULATORS

&#x20;                       |

&#x20;                       | MQTT

&#x20;                       v

&#x20;                MOSQUITTO BROKER

&#x20;                       |

&#x20;          +------------+------------+

&#x20;          |                         |

&#x20;          v                         v

&#x20;      CONTROL LOGIC         MQTT / KAFKA INTEGRATION

&#x20;          |                         |

&#x20;          |                         v

&#x20;          |                      KAFKA

&#x20;          |                         |

&#x20;          |                         v

&#x20;          |                 TELEMETRY CONSUMER

&#x20;          |                         |

&#x20;          v                         v

&#x20;   CONTROL SETTINGS             POSTGRESQL

&#x20;      DATABASE                   TELEMETRY

&#x20;          |

&#x20;          v

&#x20;   ACTUATOR DECISIONS

&#x20;          |

&#x20;          v

&#x20;     MQTT BRIDGE

&#x20;          |

&#x20;          v

&#x20;   ACTUATOR SIMULATOR





&#x20;         CONTROL DASHBOARD

&#x20;                 |

&#x20;                 v

&#x20;            FASTAPI API

&#x20;                 |

&#x20;                 v

&#x20;            POSTGRESQL





&#x20;        MONITORING AND LOGGING

&#x20;                 |

&#x20;      +----------+-----------+

&#x20;      |                      |

&#x20;      v                      v

&#x20;   PROMETHEUS             FLUENT BIT

&#x20;      |                      |

&#x20;      v                      v

&#x20;    GRAFANA              ELASTICSEARCH

&#x20;                             |

&#x20;                             v

&#x20;                           KIBANA

```



This is a logical architecture diagram. Individual event routes and actuator commands depend on the relevant application configuration.



\### 3.3 Architectural Responsibilities



Sensor simulators produce readings for different devices and buildings.



Mosquitto provides MQTT messaging between IoT components.



Kafka provides an event-streaming layer for telemetry processing.



Control Logic evaluates readings using configured thresholds and produces actuator decisions.



PostgreSQL stores the application's control settings, authentication records and telemetry data.



FastAPI exposes HTTP endpoints for the frontend and other clients.



Prometheus, Grafana and the logging stack provide operational visibility.



\## 4. Docker Compose Architecture



\### 4.1 Main Configuration



The primary local deployment configuration is:



`docker-compose.yml`



Docker Compose creates and connects the application services using a shared project network.



Containers communicate using Docker service names.



\### 4.2 Service Inventory



| Service | Responsibility |

|---|---|

| mosquitto | MQTT message broker |

| kafka | Kafka message broker |

| kafka-ui | Kafka administration interface |

| kafka-connect | Connector runtime |

| control-logic | Evaluates telemetry and control settings |

| kafka-mqtt-bridge | Bridges actuator commands to MQTT |

| sensor-simulator | Simulates sensor readings for Building 1 |

| sensor-simulator-building-2 | Simulates readings for Building 2 |

| actuator-simulator | Simulates actuator responses |

| control-api | FastAPI backend |

| telemetry-consumer | Consumes Kafka telemetry |

| control-db | PostgreSQL database |

| prometheus | Collects application metrics |

| grafana | Displays monitoring dashboards |

| elasticsearch | Stores centralised logs |

| kibana | Displays and searches log records |

| fluent-bit | Collects Docker log files |



Additional local development containers may exist outside the current Compose configuration.



\### 4.3 Network Ports



| Service | Host port |

|---|---|

| Kafka | 9092 |

| Kafka UI | 8081 |

| Kafka Connect | 8083 |

| Control API | 8000 |

| PostgreSQL ControlDB | 5435 |

| Prometheus | 9090 |

| Grafana | 3001 |

| Elasticsearch | 9200 |

| Kibana | 5601 |



Elasticsearch and Kibana host ports are bound to localhost in the reviewed local configuration.



Services that expose no host ports remain accessible through the internal Docker network.



\### 4.4 Persistent Storage



The reviewed Compose configuration uses these Docker volumes:



\- `controldb-data` — PostgreSQL database storage.

\- `grafana-data` — Grafana persistent data.

\- `elasticsearch-data` — Elasticsearch indexed data.

\- `fluentbit-state` — Fluent Bit tracking state.



The PostgreSQL volume is declared external and must exist before first use.



Do not remove persistent volumes during routine application restarts.



\## 5. Environment Configuration



\### 5.1 Prerequisites



Install:



\- Git

\- Docker Desktop with Linux container support

\- A terminal such as CMD or PowerShell



For Kubernetes deployment, also install:



\- kubectl

\- KinD

\- Kustomize support through kubectl

\- Helm, where required by additional cluster components



\### 5.2 Environment Variables



The root `.env.example` file provides the starting point for local environment configuration.



The Docker Compose configuration references variables including:



```text

DB\_PASSWORD

CONTROL\_DB\_PASSWORD

AUTH\_SECRET\_KEY

GF\_DATASOURCE\_PASSWORD

```



The database connections also use variables for database users and ports.



Use your own local secret values. Never commit `.env` files, passwords, access tokens or JWT signing secrets.



\### 5.3 Database Configuration



The reviewed Docker Compose configuration defines:



```text

Container: control-db

Image: ghcr.io/baosystems/postgis:17-3.5

Database: control\_settings\_db

Internal port: 5432

Host port: 5435

```



Database initialisation files include:



```text

Prototype/control\_settings\_docker.sql

Prototype/migrations/002\_combined\_control\_db\_schema.sql

Prototype/migrations/003\_iot\_telemetry\_data.sql

```



These scripts initialise database structures when the PostgreSQL data directory is empty.



Existing database volumes are not automatically reinitialised when SQL files change. Schema updates require a reviewed migration procedure.



\## 6. Local Docker Deployment



\### 6.1 Prepare the Project



Clone the repository:



```cmd

git clone https://github.com/D00281102/Devops\_Group\_Project.git

```



Enter the project folder:



```cmd

cd Devops\_Group\_Project

```



Configure the local `.env` file using `.env.example`.



Create the external database volume if it does not already exist:



```cmd

docker volume create controldb-data

```



\### 6.2 Validate Configuration



```cmd

docker compose config --quiet

```



Successful validation normally produces no output.



\### 6.3 Start the Application



```cmd

docker compose up -d --build

```



This starts the configured services and builds application images where required.



Some services depend on Kafka or PostgreSQL becoming healthy before they can start.



\### 6.4 Check Deployment Status



```cmd

docker compose ps

```



Inspect service logs:



```cmd

docker compose logs --tail=50 control-api

```



Check all running containers:



```cmd

docker ps

```



\### 6.5 Verify the Control API



Open:



http://localhost:8000/docs



Test the API:



```cmd

curl.exe http://localhost:8000/

```



Check Prometheus metrics:



```cmd

curl.exe http://localhost:8000/metrics

```



Expected API health response:



```json

{"status":"ok"}

```



\### 6.6 Verify Messaging and Database Services



Check the database:



```cmd

docker compose ps control-db

```



Check Kafka:



```cmd

docker compose logs --tail=50 kafka

```



Check telemetry processing:



```cmd

docker compose logs --tail=50 telemetry-consumer

```



Check Control Logic:



```cmd

docker compose logs --tail=50 control-logic

```



These checks help identify messaging failures, database connection errors and processing issues.



\## 7. Kubernetes Architecture



\### 7.1 Local Cluster



The repository includes:



`kind-config.yaml`



The reviewed configuration declares:



\- Cluster name: `devops`

\- Kubernetes node image: `kindest/node:v1.32.1`

\- One control-plane node

\- One worker node



The SCRUM-185 deployment validation was performed in a previously configured three-node KinD environment.



The recorded test environment and the current repository cluster definition are not identical.



\### 7.2 Kubernetes Resources



Kubernetes manifests are stored in:



`k8s/`



The deployment entrypoint is:



`k8s/kustomization.yaml`



The reviewed Kustomize configuration includes:



```text

namespaces.yaml

headlamp.yaml

control-api.yaml

control-dashboard.yaml

postgres-schema.yaml

mosquitto.yaml

kafka.yaml

kafka-connect.yaml

kafka-topics.yaml

mqtt-source-connector.yaml

iot-simulators.yaml

control-logic.yaml

kafka-mqtt-bridge.yaml

telemetry-consumer.yaml

ingress.yaml

```



\### 7.3 Create the Cluster



```cmd

kind create cluster --name devops --config kind-config.yaml

```



Select the cluster:



```cmd

kubectl config use-context kind-devops

```



Verify nodes:



```cmd

kubectl get nodes

```



\### 7.4 Validate Kubernetes Manifests



Render the Kubernetes resources:



```cmd

kubectl kustomize k8s

```



Review the generated resources before applying them.



\### 7.5 Deploy Kubernetes Resources



```cmd

kubectl apply -k k8s

```



Verify the namespace:



```cmd

kubectl get pods -n devops

```



Check deployments:



```cmd

kubectl get deployments -n devops

```



Check services:



```cmd

kubectl get services -n devops

```



Deployment depends on the required container images, credentials, database configuration and supporting resources being available.



\### 7.6 Ingress Configuration



The current `k8s/ingress.yaml` configures:



```text

Ingress: control-api-ingress

Namespace: devops

Ingress class: t-traefik

Backend: control-api:8000

Paths: /, /docs, /openapi.json

```



The target Kubernetes environment must provide a working ingress controller matching `t-traefik`.



The reviewed KinD configuration does not itself configure that ingress controller or external port mappings.



External ingress availability therefore requires additional environment-specific verification.



\### 7.7 API Port Forwarding



For local development:



```cmd

kubectl port-forward -n devops service/control-api 8001:8000

```



Open:



http://localhost:8001/docs



This provides an alternative to ingress during local testing.



\## 8. CI/CD Pipeline



\### 8.1 GitHub Actions



The project uses:



`.github/workflows/publish-images.yml`



Workflow name:



`Build and publish Docker images`



The workflow uses GitHub-hosted Ubuntu runners.



\### 8.2 Workflow Triggers



The pipeline runs for:



\- Pull requests targeting `main`

\- Pushes to `main`

\- Version tags beginning with `v`

\- Manual workflow dispatch



\### 8.3 Docker Images



The build matrix includes seven images:



1\. iot-control-api

2\. iot-sensor-simulator

3\. iot-actuator-simulator

4\. iot-control-logic

5\. iot-kafka-mqtt-bridge

6\. iot-kafka-connect

7\. iot-control-dashboard



\### 8.4 Pipeline Stages



The workflow performs the following:



```text

GitHub Event

&#x20;    |

&#x20;    v

Checkout Repository

&#x20;    |

&#x20;    v

Configure Docker Buildx

&#x20;    |

&#x20;    v

Docker Hub Authentication

(eligible publishing events)

&#x20;    |

&#x20;    v

Generate Image Tags

&#x20;    |

&#x20;    v

Build Docker Images

&#x20;    |

&#x20;    v

Publish Eligible Images

&#x20;    |

&#x20;    v

Docker Hub Registry

```



Docker Hub authentication uses the repository secret:



`DOCKERHUB\_TOKEN`



Pull requests perform image builds without pushing images.



Eligible push events publish images to Docker Hub.



\### 8.5 Image Versioning



The workflow uses Docker metadata to generate image tags.



These can include:



\- Branch tags

\- Version tags

\- Commit SHA tags

\- `latest` on the default branch



Commit-specific image tags are preferable for reproducible deployments.



\### 8.6 Deployment Boundary



The workflow automates image building and publishing.



It does not currently include an automatic Kubernetes deployment step.



The `k8s-dockerhub/` configuration provides a separate deployment approach using images published to Docker Hub.



The application should only be deployed using image references that exist and can be accessed by the target cluster.



\## 9. Monitoring Architecture



\### 9.1 Prometheus



Prometheus collects Control API metrics from:



`control-api:8000/metrics`



The scrape configuration is stored in:



`monitoring/prometheus.yml`



The configured scrape interval is 15 seconds.



Prometheus interface:



http://localhost:9090



\### 9.2 Grafana



Grafana provides dashboards for operational monitoring.



Local interface:



http://localhost:3001



The reviewed monitoring implementation includes an eight-panel FastAPI dashboard showing:



\- API availability

\- Total HTTP requests

\- HTTP error rate

\- API memory usage

\- HTTP request rate

\- Average response time

\- API CPU usage

\- HTTP status codes



The existing IoT Sensor Dashboard is preserved.



\### 9.3 Prometheus Alerts



Alert rules are defined in:



`monitoring/rules/alerts.yml`



Configured alerts:



| Alert | Condition |

|---|---|

| ControlAPIDown | API unavailable for one minute |

| HighAPIErrorRate | More than 5% HTTP 5xx errors for two minutes |

| SlowAPIResponses | Average response time above one second for two minutes |



Testing completed during SCRUM-314:



\- Real API downtime and recovery testing.

\- Automated high-error-rate alert test.

\- Automated slow-response alert test.

\- Prometheus rule-health verification.



Automated tests are defined in:



`monitoring/rules/alerts.test.yml`



External alert notifications have not been configured.



\## 10. Centralised Logging



\### 10.1 Logging Architecture



```text

Docker Container Logs

&#x20;         |

&#x20;         v

&#x20;      Fluent Bit

&#x20;         |

&#x20;         v

&#x20;    Elasticsearch

&#x20;         |

&#x20;         v

&#x20;       Kibana

```



\### 10.2 Fluent Bit



Configuration files:



```text

logging/fluent-bit.conf

logging/parsers.conf

```



Fluent Bit reads Docker JSON log files and forwards records to Elasticsearch.



The Docker container log directory is mounted read-only.



\### 10.3 Elasticsearch



Local API:



http://localhost:9200



The application log index is:



`devops-logs`



Elasticsearch uses a persistent Docker volume.



\### 10.4 Kibana



Local interface:



http://localhost:5601



Configured data view:



`DevOps Logs`



Index pattern:



`devops-logs`



Timestamp:



`@timestamp`



The saved Discover search is:



`DevOps Centralised Logs`



\### 10.5 Logging Verification



List Elasticsearch indices:



```cmd

curl.exe "http://localhost:9200/\_cat/indices?v"

```



Search the log index:



```cmd

curl.exe "http://localhost:9200/devops-logs/\_search?size=1\&pretty"

```



During SCRUM-315 testing, Kibana Discover displayed 2,002 log documents.



The collected entries included Control API requests and Kafka-related error messages.



This confirms successful local log ingestion and search during the recorded test.



\## 11. Deployment Validation



\### 11.1 Recorded Kubernetes Testing



SCRUM-185 documented successful local Kubernetes Control API deployment testing.



Evidence included:



\- Healthy Control API deployment.

\- Successful rollout.

\- Versioned image deployment.

\- Deployment revision history.

\- Controlled rollback.

\- Restoration of the intended image version.



\### 11.2 Recorded Image Version



The locally tested image was:



`iot-control-api:v1.0.0`



The versioned image was loaded into the local KinD environment.



The report did not verify publication of that image to an external registry.



\### 11.3 Deployment Rollback



A recorded rollback test used:



```cmd

kubectl rollout undo deployment/control-api -n devops --to-revision=3

```



The deployment returned to:



`iot-control-api:local`



It was subsequently restored to:



`iot-control-api:v1.0.0`



Both rollouts completed successfully in the recorded local test.



The two tags referenced the same underlying application image, so this demonstrated Kubernetes revision management rather than recovery between different application builds.



\## 12. Troubleshooting Guide



\### 12.1 Container Will Not Start



Inspect running services:



```cmd

docker compose ps

```



View service logs:



```cmd

docker compose logs --tail=100 control-api

```



Check environment variables and service dependencies.



\### 12.2 Database Connection Failure



Check PostgreSQL:



```cmd

docker compose ps control-db

```



Inspect logs:



```cmd

docker compose logs --tail=50 control-db

```



Verify the local `.env` configuration and database hostname.



\### 12.3 Kafka Connection Failure



Check the Kafka broker:



```cmd

docker compose logs --tail=100 kafka

```



Check Kafka Connect:



```cmd

docker compose logs --tail=100 kafka-connect

```



Confirm that the configured Kafka listener addresses match the environment.



\### 12.4 Prometheus Target Down



Open:



http://localhost:9090/targets



Check the Control API:



```cmd

docker compose ps control-api

```



Verify:



http://localhost:8000/metrics



\### 12.5 Logs Not Appearing in Kibana



Check Fluent Bit:



```cmd

docker compose logs --tail=50 fluent-bit

```



Check Elasticsearch:



```cmd

curl.exe http://localhost:9200

```



Confirm that the `devops-logs` index exists.



In Kibana Discover, verify the selected data view and time range.



\### 12.6 Kubernetes Pod Failure



Check pods:



```cmd

kubectl get pods -n devops

```



Describe a failing pod:



```cmd

kubectl describe pod POD\_NAME -n devops

```



Inspect logs:



```cmd

kubectl logs POD\_NAME -n devops

```



Replace `POD\_NAME` with the actual pod name.



\### 12.7 Docker Memory Pressure



Elasticsearch, Kibana and Kubernetes can consume significant memory.



Monitor containers using:



```cmd

docker stats --no-stream

```



Temporarily stop unused local development containers when necessary, after confirming they are not required for other work.



\## 13. Recovery and Rollback Procedures



\### 13.1 Restart a Docker Service



```cmd

docker compose restart control-api

```



\### 13.2 Recreate a Service



```cmd

docker compose up -d --build control-api

```



\### 13.3 Kubernetes Rollout Validation



```cmd

kubectl rollout status deployment/control-api -n devops

```



\### 13.4 Kubernetes Rollback



```cmd

kubectl rollout undo deployment/control-api -n devops

```



Verify recovery:



```cmd

kubectl rollout status deployment/control-api -n devops

```



Check the deployed image and application health after the rollback.



\### 13.5 Database Recovery



PostgreSQL data is preserved using its named Docker volume.



Avoid deleting the database volume during recovery.



A persistent volume is not a substitute for a database backup.



Production recovery should include tested database backups, restoration procedures and verification of data consistency.



\### 13.6 Stop the Docker Stack



```cmd

docker compose down

```



This stops and removes Compose-managed containers and networks while retaining named volumes by default.



Do not run `docker compose down -v` during routine maintenance because it may remove persistent application data.



\## 14. Security Considerations



The current configurations are intended primarily for local development and testing.



Security improvements required before production deployment include:



\- Enforcing authentication and authorisation.

\- Securing database credentials and JWT secrets.

\- Enabling appropriate Elasticsearch security.

\- Restricting access to dashboards and monitoring endpoints.

\- Configuring secure MQTT access.

\- Reviewing Kubernetes RBAC permissions.

\- Using TLS for exposed application traffic.

\- Defining secure secret-management procedures.

\- Restricting access to Docker host log files.

\- Implementing backup and recovery policies.



\## 15. Known Limitations



The following limitations were identified during the reviewed work:



1\. The repository KinD configuration differs from the previously tested three-node environment.

2\. The configured `t-traefik` ingress class requires a matching ingress controller.

3\. Automated Kubernetes deployment is not part of the existing GitHub Actions workflow.

4\. SCRUM-185 rollback testing used two tags of the same application image.

5\. External Prometheus alert notifications have not been configured.

6\. Elasticsearch authentication is disabled in the local development setup.

7\. Full production security hardening has not been demonstrated.

8\. Complete end-to-end Kubernetes validation of all project services is not established by the reviewed evidence.



These limitations do not invalidate the completed local tests, but should be addressed before production deployment.



\## 16. Supporting Project Documentation



The following repository files provide additional implementation and testing details:



| File | Purpose |

|---|---|

| containerized-setup.md | Docker, Kafka, API and Kubernetes setup history |

| local-setup.md | Manual local development instructions |

| docker-compose.yml | Current local container definitions |

| kind-config.yaml | Local Kubernetes cluster definition |

| k8s/kustomization.yaml | Kubernetes deployment entrypoint |

| k8s-dockerhub/ | Docker Hub image deployment overlay |

| .github/workflows/publish-images.yml | Container image build and publishing workflow |

| monitoring/README.md | Monitoring and logging setup |

| SCRUM-185-deployment-validation.md | Kubernetes rollout and rollback evidence |



Some older documentation sections represent historical configurations. The current deployment files should be checked when reproducing the system.



\## 17. Verification Summary



| Component | Evidence reviewed |

|---|---|

| Control API | HTTP responses and exposed metrics |

| Prometheus | Healthy scraping and evaluated alerts |

| Grafana | Operational monitoring dashboard |

| Alerting | Live downtime/recovery and automated rule tests |

| Fluent Bit | Docker log collection |

| Elasticsearch | Indexed log documents |

| Kibana | Searchable logs in Discover |

| Kubernetes | Recorded Control API rollout and rollback tests |

| CI/CD | GitHub Actions workflow configuration reviewed |

| Docker Compose | Local service configuration reviewed |



Configuring a component is not by itself proof of a successful production deployment. This document distinguishes recorded tests from configuration review.



\## 18. Conclusion



The DevOps Group Project uses a containerised architecture integrating IoT messaging, event streaming, backend services, PostgreSQL and operational monitoring.



Docker Compose supports local integration, while Kubernetes manifests provide an orchestration configuration.



GitHub Actions automates container image builds and eligible Docker Hub publishing.



Prometheus, Grafana, Fluent Bit, Elasticsearch and Kibana provide monitoring, alert evaluation and centralised logging capabilities.



The reviewed project evidence demonstrates successful local monitoring and logging verification, together with recorded Kubernetes Control API rollout and rollback tests.



Further integration validation and security hardening would be required before production deployment.



\---



\*\*Jira:\*\* SCRUM-197



\*\*Repository:\*\* https://github.com/D00281102/Devops\_Group\_Project



\*\*Feature branch:\*\* feature/SCRUM-197-documentation



\*\*Document:\*\* SCRUM-197-technical-architecture.md



