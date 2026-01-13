# Metrics Monitoring Stack with Prometheus

A production-ready Flask application instrumented with Prometheus metrics, deployed on Kubernetes with automatic service discovery via ServiceMonitor.

## 📋 Overview

This project demonstrates a complete metrics monitoring setup combining:
- **Flask Application**: Python web server exposing Prometheus metrics endpoint
- **Docker**: Container image for consistent deployment
- **Kubernetes**: Orchestration with Service discovery
- **Prometheus**: Metrics collection via kube-prometheus-stack

## 🏗️ Architecture

```
┌─────────────┐
│   Flask App │ (Port 5000)
└──────┬──────┘
       │ (Exposes metrics)
       │
┌──────▼────────────────┐
│ Kubernetes Service    │ (NodePort:30000)
└──────┬────────────────┘
       │ (Service labels)
       │
┌──────▼──────────────────┐
│   ServiceMonitor        │ (Detects & labels)
└──────┬──────────────────┘
       │ (Scrape targets)
       │
┌──────▼──────────────────┐
│   Prometheus            │ (Collects metrics)
└─────────────────────────┘
```

## 📁 Project Structure

```
.
├── app.py                    # Flask application with Prometheus metrics
├── Dockerfile               # Container image definition
├── requirements.txt         # Python dependencies
├── templates/
│   └── index.html          # HTML template
└── kubernetes/
    ├── deployment.yaml     # Kubernetes Deployment
    ├── service.yaml        # Kubernetes Service (NodePort)
    └── servicemonitor.yaml # Prometheus ServiceMonitor
```

## 🚀 Quick Start

### 1. Build Docker Image

```bash
docker build -t syedshakir1/instrumenting-metrics:latest .
docker push syedshakir1/instrumenting-metrics:latest
```

### 2. Deploy to Kubernetes

Ensure you have kube-prometheus-stack installed:

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace
```

Deploy manifests:

```bash
# Create default namespace if needed
kubectl create namespace default

# Apply Kubernetes manifests
kubectl apply -f kubernetes/deployment.yaml
kubectl apply -f kubernetes/service.yaml
kubectl apply -f kubernetes/servicemonitor.yaml
```

### 3. Verify Deployment

```bash
# Check deployment status
kubectl get deployments
kubectl get svc
kubectl get pods

# View ServiceMonitor
kubectl get servicemonitor -n monitoring

# Check logs
kubectl logs -l app=metrics
```

### 4. Access Metrics

**Direct access (Port-forward for development):**
```bash
kubectl port-forward svc/metrics-service 5000:5000
# Visit http://localhost:5000/metrics
```

**NodePort access:**
```
http://<node-ip>:30000/metrics
```

**From Prometheus UI:**
```bash
kubectl port-forward -n monitoring svc/prometheus-kube-prometheus-prometheus 9090:9090
# Visit http://localhost:9090
# Query: `up{job="metrics"}`
```

## 📊 YAML Manifest Details

### Deployment (`deployment.yaml`)

| Field | Purpose |
|-------|---------|
| `replicas: 1` | Single instance of the Flask app |
| `image: syedshakir1/instrumenting-metrics` | Docker image with Flask and Prometheus exporter |
| `containerPort: 5000` | Exposes application port |

### Service (`service.yaml`)

| Field | Purpose |
|-------|---------|
| `type: NodePort` | Exposes service outside cluster on port 30000 |
| `port: 5000` | Service port (internal) |
| `targetPort: 5000` | Maps to container port |
| `selector: {app: metrics}` | Routes traffic to pods with this label |
| `labels: {app: metrics}` | **CRITICAL**: ServiceMonitor matches this label |

**⚠️ Important**: The Service label `app: metrics` must exactly match the ServiceMonitor selector.

### ServiceMonitor (`servicemonitor.yaml`)

| Field | Purpose |
|-------|---------|
| `release: prometheus` | Helm release name for Prometheus discovery |
| `labels: {app: metrics}` | Prometheus finds this resource |
| `selector: {matchLabels: {app: metrics}}` | Matches Service labels in target namespace |
| `namespaceSelector: {matchNames: [default]}` | Monitors Services in `default` namespace only |
| `endpoints.port: web` | Service port name to scrape |
| `endpoints.path: /metrics` | Metrics endpoint path |
| `endpoints.interval: 2s` | Scrape frequency (2 seconds) |

## 🔧 Flask Application (`app.py`)

### Key Components

```python
from flask import Flask, render_template, Response
from prometheus_flask_exporter import PrometheusMetrics
from prometheus_client import generate_latest

app = Flask(__name__)
metrics = PrometheusMetrics(app)
```

**Metrics Exported:**
- `app_info`: Application version and metadata
- `flask_http_request_duration_seconds`: Request latency histogram
- `flask_http_request_total`: Total HTTP requests counter

### Metrics Endpoint

```python
@app.route('/metrics')
def metrics_view():
    return Response(generate_latest(), mimetype='text/plain')
```

Uses `prometheus_client.generate_latest()` to serialize metrics in Prometheus text format.

## 📦 Docker Configuration

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt /app
RUN pip install --no-cache-dir -r requirements.txt
COPY . /app
EXPOSE 5000
ENTRYPOINT ["python"]
CMD ["app.py"]
```

**Optimizations:**
- `python:3.12-slim`: Minimal base image (~150MB)
- `--no-cache-dir`: Reduces image size
- Single EXPOSE declaration
- Explicit ENTRYPOINT and CMD for clarity

## 📋 Dependencies

```
Flask==3.0.3
prometheus-flask-exporter==0.23.0
prometheus-client==0.20.0
```

## 🔍 Troubleshooting

### ServiceMonitor not discovered by Prometheus

**Issue**: ServiceMonitor exists but metrics aren't scraped.

**Solutions:**
1. Verify Helm release label: `release: prometheus` must match your Prometheus installation name
2. Check namespace: ServiceMonitor must be in `monitoring` namespace
3. Verify Service is in `default` namespace (matches ServiceMonitor selector)
4. Service must have label `app: metrics`

```bash
# Debug commands
kubectl get servicemonitor -n monitoring -o yaml
kubectl get svc -n default -o yaml
kubectl logs -n monitoring prometheus-kube-prometheus-prometheus-0
```

### Metrics endpoint returns 404

1. Port-forward to pod and test directly:
```bash
kubectl port-forward pod/<pod-name> 5000:5000
curl http://localhost:5000/metrics
```

2. Check Flask logs:
```bash
kubectl logs -l app=metrics
```

### High memory/CPU usage

- Reduce scrape interval in ServiceMonitor (currently `2s`)
- Check Flask application logs for infinite loops
- Monitor container resource limits

## 🎯 Next Steps

1. **Add resource limits** to Deployment:
```yaml
resources:
  requests:
    memory: "128Mi"
    cpu: "100m"
  limits:
    memory: "256Mi"
    cpu: "500m"
```

2. **Configure Prometheus retention**:
```yaml
retention: 30d
```

3. **Add alerting rules** for critical metrics

4. **Set up Grafana dashboards** to visualize metrics

5. **Implement autoscaling** with HPA based on metrics

## 📚 References

- [Prometheus Operator](https://prometheus-operator.dev/)
- [Flask Prometheus Exporter](https://github.com/rycus86/prometheus-flask-exporter)
- [Kubernetes ServiceMonitor](https://prometheus-operator.dev/docs/operator/latest/api-types/#servicemonitor)
- [kube-prometheus-stack Helm Chart](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack)

## 📝 License

Your organization's license here.

---

**Author**: Syed Shakir  
**Version**: 1.0  
**Last Updated**: January 2026