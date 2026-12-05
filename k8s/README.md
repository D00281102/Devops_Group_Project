# Kubernetes deployment guide

The team-facing Argo CD deployment guide, activation and verification
commands, feature-branch instructions, and Jira subtasks have moved to
[containerized-setup.md](../containerized-setup.md#gitops-deployment-management-with-argo-cd).

The production Argo CD Application manifest is
[argocd/application.yaml](argocd/application.yaml). It targets `main`; use
`<branch name>` only when testing a pushed feature branch in a local cluster.

## Resource sizing and API autoscaling

The `control-api` Deployment requests `250m` CPU and `256Mi` memory and is
limited to `1` CPU and `512Mi`. Its HPA targets 70% average CPU utilization,
scales between one and four replicas, and waits five minutes before scaling
down (at most one pod per minute). The `control-logic` worker requests `100m`
CPU and `128Mi` memory and is limited to `500m` CPU and `256Mi`; it remains at
one replica because each worker consumes device-control messages.

The cluster must have the metrics API available for CPU-based HPA decisions.
After deploying, check `kubectl top pods -n iot-app` and
`kubectl get hpa control-api -n iot-app`; the HPA should report CPU metrics
rather than `<unknown>`.

To exercise scaling in a non-production cluster, start a short, bounded load
against the database-backed telemetry endpoint from inside the cluster:

```powershell
kubectl run control-api-load -n iot-app --image=busybox:1.36 --restart=Never --limits=cpu=100m,memory=32Mi --command -- sh -c 'for n in 1 2 3 4; do (while true; do wget -q -O /dev/null "http://control-api:8000/telemetry/?limit=100" || echo "request failed"; done) & done; sleep 180; kill $(jobs -p); wait'
```

While it runs, watch `kubectl get hpa control-api -n iot-app --watch` and
`kubectl get pods -n iot-app --watch`. Confirm replicas increase only when
observed CPU exceeds the target, new pods become Ready, and no
`request failed` messages appear in `kubectl logs pod/control-api-load -n
iot-app`. Once the load stops, confirm the API stays Ready and returns to one
replica after the five-minute stabilization window. Remove the completed test
pod with `kubectl delete pod control-api-load -n iot-app`.
