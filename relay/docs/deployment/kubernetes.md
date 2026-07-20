# Kubernetes Deployment

Deploy Relay to a Kubernetes cluster with production-grade manifests.

## Namespace

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: relay
  labels:
    app.kubernetes.io/name: relay
    app.kubernetes.io/part-of: relay
```

## Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: relay
  namespace: relay
  labels:
    app: relay
    app.kubernetes.io/name: relay
spec:
  replicas: 3
  selector:
    matchLabels:
      app: relay
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 1
      maxSurge: 1
  template:
    metadata:
      labels:
        app: relay
    spec:
      serviceAccountName: relay
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 1000
      containers:
        - name: relay
          image: relay:latest
          ports:
            - name: http
              containerPort: 8000
              protocol: TCP
            - name: metrics
              containerPort: 9090
              protocol: TCP
          envFrom:
            - configMapRef:
                name: relay-config
            - secretRef:
                name: relay-secrets
          resources:
            requests:
              cpu: 500m
              memory: 512Mi
            limits:
              cpu: "2"
              memory: 2Gi
          livenessProbe:
            httpGet:
              path: /health
              port: http
            initialDelaySeconds: 15
            periodSeconds: 20
            timeoutSeconds: 5
            failureThreshold: 3
          readinessProbe:
            httpGet:
              path: /ready
              port: http
            initialDelaySeconds: 5
            periodSeconds: 10
            timeoutSeconds: 3
            failureThreshold: 3
          startupProbe:
            httpGet:
              path: /health
              port: http
            failureThreshold: 30
            periodSeconds: 2
          volumeMounts:
            - name: config
              mountPath: /app/config
              readOnly: true
            - name: data
              mountPath: /app/data
      volumes:
        - name: config
          configMap:
            name: relay-runtime-config
        - name: data
          persistentVolumeClaim:
            claimName: relay-data
```

## Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: relay
  namespace: relay
  labels:
    app: relay
spec:
  type: ClusterIP
  ports:
    - name: http
      port: 8000
      targetPort: http
      protocol: TCP
    - name: metrics
      port: 9090
      targetPort: metrics
      protocol: TCP
  selector:
    app: relay
```

## ConfigMap

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: relay-config
  namespace: relay
data:
  RELAY_ENV: "production"
  RELAY_LOG_LEVEL: "info"
  RELAY_HOST: "0.0.0.0"
  RELAY_PORT: "8000"
  RELAY_MAX_WORKERS: "4"
  RELAY_RATE_LIMIT: "200/minute"
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: relay-runtime-config
  namespace: relay
data:
  relay.yaml: |
    server:
      host: 0.0.0.0
      port: 8000
    metrics:
      enabled: true
      port: 9090
    logging:
      level: info
      format: json
```

## Secrets

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: relay-secrets
  namespace: relay
type: Opaque
stringData:
  RELAY_API_KEY: "your-api-key"
  RELAY_SECRET_KEY: "your-secret-key"
  RELAY_DATABASE_URL: "postgresql://relay:password@postgres:5432/relay"
  RELAY_REDIS_URL: "redis://redis:6379/0"
```

For production, use an external secret manager:

```yaml
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: relay-secrets
  namespace: relay
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: vault-backend
    kind: ClusterSecretStore
  target:
    name: relay-secrets
  data:
    - secretKey: RELAY_API_KEY
      remoteRef:
        key: relay/api-key
    - secretKey: RELAY_SECRET_KEY
      remoteRef:
        key: relay/secret-key
```

## Ingress

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: relay
  namespace: relay
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/rate-limit: "100"
    nginx.ingress.kubernetes.io/proxy-body-size: "10m"
    nginx.ingress.kubernetes.io/proxy-read-timeout: "120"
    nginx.ingress.kubernetes.io/proxy-send-timeout: "120"
    cert-manager.io/cluster-issuer: letsencrypt-prod
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - relay.example.com
      secretName: relay-tls
  rules:
    - host: relay.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: relay
                port:
                  number: 8000
```

## Horizontal Pod Autoscaler

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: relay
  namespace: relay
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: relay
  minReplicas: 2
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
    - type: Resource
      resource:
        name: memory
        target:
          type: Utilization
          averageUtilization: 80
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
        - type: Pods
          value: 2
          periodSeconds: 60
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
        - type: Pods
          value: 1
          periodSeconds: 120
```

## Service Account

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: relay
  namespace: relay
  labels:
    app: relay
```

## Pod Disruption Budget

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: relay
  namespace: relay
spec:
  minAvailable: 2
  selector:
    matchLabels:
      app: relay
```
