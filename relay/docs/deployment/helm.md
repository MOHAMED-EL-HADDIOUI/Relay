# Helm Chart

Deploy Relay using the official Helm chart for Kubernetes.

## Add the Helm Repository

```bash
helm repo add relay https://charts.relay.dev
helm repo update
```

## Installation

```bash
helm install relay relay/relay \
  --namespace relay \
  --create-namespace \
  --set api.key="your-api-key" \
  --set secret.key="your-secret-key"
```

Using a values file:

```bash
helm install relay relay/relay \
  --namespace relay \
  --create-namespace \
  -f values.yaml
```

## values.yaml Reference

### Image

```yaml
image:
  repository: relay/relay
  tag: "1.0.0"
  pullPolicy: IfNotPresent

imagePullSecrets: []
```

### Replicas

```yaml
replicaCount: 3

autoscaling:
  enabled: true
  minReplicas: 2
  maxReplicas: 10
  targetCPUUtilization: 70
  targetMemoryUtilization: 80
```

### Service

```yaml
service:
  type: ClusterIP
  port: 8000
  annotations: {}
```

### Ingress

```yaml
ingress:
  enabled: true
  className: nginx
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
  hosts:
    - host: relay.example.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: relay-tls
      hosts:
        - relay.example.com
```

### Resources

```yaml
resources:
  requests:
    cpu: 500m
    memory: 512Mi
  limits:
    cpu: "2"
    memory: 2Gi
```

### Environment Variables

```yaml
env:
  - name: RELAY_ENV
    value: production
  - name: RELAY_LOG_LEVEL
    value: info
  - name: RELAY_PORT
    value: "8000"
  - name: RELAY_MAX_WORKERS
    value: "4"
  - name: RELAY_RATE_LIMIT
    value: "200/minute"

envFrom:
  - configMapRef:
      name: relay-config
```

### Secrets

```yaml
api:
  key: ""
  existingSecret: ""
  existingSecretKey: ""

secret:
  key: ""
  existingSecret: ""
  existingSecretKey: ""

database:
  url: ""
  existingSecret: ""
  existingSecretKey: ""

redis:
  url: ""
  existingSecret: ""
  existingSecretKey: ""
```

### Probes

```yaml
livenessProbe:
  enabled: true
  path: /health
  initialDelaySeconds: 15
  periodSeconds: 20
  timeoutSeconds: 5
  failureThreshold: 3

readinessProbe:
  enabled: true
  path: /ready
  initialDelaySeconds: 5
  periodSeconds: 10
  timeoutSeconds: 3
  failureThreshold: 3

startupProbe:
  enabled: true
  path: /health
  failureThreshold: 30
  periodSeconds: 2
```

### Volumes and Persistence

```yaml
persistence:
  enabled: true
  storageClass: ""
  accessModes:
    - ReadWriteOnce
  size: 10Gi

volumeMounts:
  - name: config
    mountPath: /app/config
    readOnly: true

configMaps:
  relay-runtime-config:
    relay.yaml: |
      server:
        host: 0.0.0.0
        port: 8000
      metrics:
        enabled: true
        port: 9090
```

### Metrics

```yaml
metrics:
  enabled: true
  port: 9090
  serviceMonitor:
    enabled: true
    namespace: monitoring
    interval: 15s
    scrapeTimeout: 10s
```

### Service Account

```yaml
serviceAccount:
  create: true
  name: ""
  annotations: {}
```

### Pod Disruption Budget

```yaml
podDisruptionBudget:
  enabled: true
  minAvailable: 2
```

### Security Context

```yaml
podSecurityContext:
  runAsNonRoot: true
  runAsUser: 1000
  fsGroup: 1000

securityContext:
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities:
    drop:
      - ALL
```

### Node Scheduling

```yaml
nodeSelector: {}

tolerations: []

affinity: {}

topologySpreadConstraints: []
```

## Upgrade

```bash
helm upgrade relay relay/relay \
  --namespace relay \
  -f values.yaml \
  --reuse-values
```

## Rollback

```bash
helm rollback relay 1 --namespace relay
```

## Uninstall

```bash
helm uninstall relay --namespace relay
kubectl delete pvc -l app.kubernetes.io/instance=relay -n relay
```

## Custom Configuration

Override defaults per environment:

```yaml
# values-production.yaml
replicaCount: 5

resources:
  requests:
    cpu: "1"
    memory: 1Gi
  limits:
    cpu: "4"
    memory: 4Gi

autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 20

metrics:
  enabled: true
  serviceMonitor:
    enabled: true
```

```bash
helm install relay relay/relay \
  -f values.yaml \
  -f values-production.yaml
```
