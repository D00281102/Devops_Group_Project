

\# SCRUM-192 — Centralised Monitoring, Alerting and Logging



\## 1. Overview



This implementation provides monitoring, alerting and centralised logging for the DevOps IoT application.



The monitoring stack uses:

\- FastAPI and prometheus-fastapi-instrumentator

\- Prometheus for collecting metrics and evaluating alerts

\- Grafana for visualising API performance

\- Fluent Bit for collecting Docker container logs

\- Elasticsearch for storing and searching logs

\- Kibana for viewing and investigating logs



\## 2. Prometheus Metrics



The Control API exposes Prometheus-compatible metrics at:



http://localhost:8000/metrics



The metrics endpoint includes HTTP request counts, response durations and process-level metrics.



The implementation is located in:

\- Prototype/api/main.py

\- Prototype/requirements.txt



Testing:

\- Confirmed the /metrics endpoint returned HTTP 200.

\- Verified metrics were available for Prometheus to scrape.



\## 3. Prometheus Configuration



Prometheus runs through Docker Compose on:



http://localhost:9090



Configuration file:

monitoring/prometheus.yml



The Control API is scraped at:

control-api:8000/metrics



Scrape interval: 15 seconds.



Testing:

\- Opened the Prometheus Targets page.

\- Verified the control-api target displayed UP (1/1 healthy).



\## 4. Grafana Dashboard



Grafana is accessible at:



http://localhost:3001



The existing IoT Sensor Dashboard is retained.



An additional FastAPI API Monitoring dashboard was created with eight panels:



1\. API Availability

2\. Total HTTP Requests

3\. HTTP Error Rate

4\. API Memory Usage

5\. HTTP Request Rate

6\. Average Response Time

7\. API CPU Usage

8\. HTTP Status Codes



Files:

\- Prototype/grafana/provisioning/datasources/prometheus.yml

\- Prototype/grafana/dashboards/fastapi-api-monitoring.json



Testing:

\- Verified the Prometheus datasource connection.

\- Confirmed the dashboard displayed live API metrics.



\## 5. Prometheus Alert Rules



Alert configuration:

monitoring/rules/alerts.yml



Three alert rules were implemented:



\### ControlAPIDown

Triggers when the Control API is unavailable for one minute.



\### HighAPIErrorRate

Triggers when the HTTP 5xx error ratio exceeds 5% for two minutes.



\### SlowAPIResponses

Triggers when the average HTTP response time exceeds one second for two minutes.



Testing completed:

\- Stopped the Control API container.

\- Confirmed ControlAPIDown entered FIRING state.

\- Restarted the API.

\- Verified the API became available again.

\- Confirmed the alert returned to Inactive.



The other two rules have been configured but have not been independently triggered and verified.



Prometheus currently evaluates alerts internally.

External alert notifications through Alertmanager have not been configured.



\## 6. Centralised Logging



Centralised logging uses the following flow:



Docker container logs

&#x20;       |

&#x20;       v

&#x20;    Fluent Bit

&#x20;       |

&#x20;       v

&#x20;  Elasticsearch

&#x20;       |

&#x20;       v

&#x20;     Kibana



\### Fluent Bit



Fluent Bit reads Docker JSON log files and forwards records to Elasticsearch.



Configuration files:

\- logging/fluent-bit.conf

\- logging/parsers.conf



The Docker log directory is mounted read-only.



\### Elasticsearch



Elasticsearch version: 8.17.0



Local endpoint:

http://localhost:9200



Log index:

devops-logs



An Elasticsearch data volume preserves indexed logs across container recreation.



The local development configuration runs in single-node mode with authentication disabled. The Elasticsearch host port is restricted to localhost. Authentication and access controls are required before production deployment.



\### Kibana



Kibana version: 8.17.0



Local endpoint:

http://localhost:5601



Data view:

DevOps Logs



Index pattern:

devops-logs



Timestamp field:

@timestamp



Saved Discover search:

DevOps Centralised Logs



Testing:

\- Confirmed Elasticsearch responded successfully.

\- Verified Fluent Bit detected Docker log files.

\- Confirmed records were indexed into devops-logs.

\- Retrieved an actual Control API GET /metrics log record.

\- Viewed 2,002 documents in Kibana Discover during testing.

\- Confirmed log messages, timestamps and streams were visible.



The log count represents the observed test result, not a fixed number.



\## 7. Useful Verification Commands



Check running services:



docker compose ps



Check Control API metrics:



curl.exe http://localhost:8000/metrics



Check Elasticsearch:



curl.exe http://localhost:9200



List Elasticsearch indices:



curl.exe "http://localhost:9200/\_cat/indices?v"



Search a log document:



curl.exe "http://localhost:9200/devops-logs/\_search?size=1\&pretty"



Check Fluent Bit:



docker compose logs --tail=40 fluent-bit



Open the monitoring interfaces:



Prometheus: http://localhost:9090

Grafana: http://localhost:3001

Kibana: http://localhost:5601



\## 8. Evidence and Test Results



The following verification activities were completed:



\- FastAPI metrics endpoint returned HTTP 200.

\- Prometheus successfully scraped Control API metrics.

\- Grafana displayed API performance information.

\- Prometheus detected API downtime and recovery.

\- Fluent Bit monitored Docker container log files.

\- Elasticsearch stored forwarded log documents.

\- Kibana Discover displayed searchable application logs.



Evidence screenshots are attached to the relevant SCRUM-192 Jira subtasks.



\## 9. Limitations and Future Improvements



\- Test HighAPIErrorRate with controlled HTTP 5xx responses.

\- Test SlowAPIResponses with controlled request delays.

\- Add Alertmanager or another alert notification mechanism.

\- Apply production-grade authentication and access controls.

\- Add log retention and index lifecycle policies.

\- Validate the stack under Kubernetes deployment.

\- Consider container-name enrichment for easier log filtering.



\## 10. Git Repository



Repository:

https://github.com/D00281102/Devops\_Group\_Project



Implementation branch:

feature/SCRUM-192-monitoring



Centralised logging commit:

9244706



Parent Jira story:

SCRUM-192



Related subtasks:

SCRUM-311 — Set up Prometheus metrics

SCRUM-312 — Connect Prometheus

SCRUM-313 — Configure Grafana

SCRUM-314 — Set up alerts

SCRUM-315 — Test and document



