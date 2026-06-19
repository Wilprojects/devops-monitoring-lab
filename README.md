# Proyecto Final - DevOps Monitoring

Proyecto final de monitoreo para una arquitectura de microservicios usando **Prometheus, Grafana, Loki, Jaeger, Alertmanager** y un **Security Pipeline**.

## 1. Arquitectura

La aplicación está compuesta por tres microservicios Python con Flask:

| Servicio | Archivo | Puerto | Función |
|---|---|---:|---|
| API Gateway | `api-gateway.py` | 5000 | Recibe la solicitud principal, valida autenticación y consulta datos. |
| Auth Service | `auth-service.py` | 5001 | Valida un token simulado y devuelve información del usuario. |
| Data Service | `data-service.py` | 5002 | Simula una consulta a base de datos y retorna información de negocio. |

Flujo principal:

```text
Cliente -> API Gateway -> Auth Service -> Data Service -> API Gateway -> Cliente
```

## 2. Stack de monitoreo

| Componente | Puerto | Uso |
|---|---:|---|
| Prometheus | 9090 | Recolección de métricas y evaluación de alertas. |
| Grafana | 3000 | Visualización de dashboards. |
| Loki | 3100 | Centralización de logs. |
| Promtail | 9080 | Envío de logs hacia Loki. |
| Jaeger | 16686 | Visualización de trazas distribuidas. |
| Alertmanager | 9093 | Gestión de notificaciones de alertas. |

## 3. Requisitos

- Python 3.10 o superior
- Docker Desktop
- Git Bash, PowerShell o WSL
- Prometheus, Grafana, Loki, Promtail, Jaeger y Alertmanager vía Docker Compose
- Herramientas de seguridad: `semgrep`, `pip-audit`, `trivy` y TruffleHog vía Docker

Instalar dependencias Python:

```bash
pip install -r requirements.txt
```

## 4. Ejecución del proyecto

Levantar el stack de monitoreo:

```bash
docker compose -f docker-compose-full.yml up -d
```

Ejecutar los microservicios en terminales separadas:

```bash
python auth-service.py
python data-service.py
python api-gateway.py
```

Probar el endpoint principal:

```bash
curl http://localhost:5000/api/data
```

Verificar métricas:

```bash
curl http://localhost:5000/metrics
curl http://localhost:5001/metrics
curl http://localhost:5002/metrics
```

## 5. Dashboards implementados

Se crearon los siguientes dashboards en Grafana:

| Dashboard | Archivo exportado |
|---|---|
| Service Overview | `Dashboard 1_ Service Overview.json` |
| Business Metrics | `Dashboard 2_ Business Metrics.json` |
| Logs Microservices | `Dashboard 3_ Logs Microservices.json` |
| Security Dashboard | `Dashboard 4_ Security Dashboard.json` |

## 6. Observabilidad implementada

- **Métricas:** requests totales, duración de requests, errores, throughput, métricas de negocio y métricas de autenticación.
- **Logs:** logs estructurados en JSON con `service`, `level`, `message` y `request_id`.
- **Trazas:** trazas distribuidas end-to-end entre API Gateway, Auth Service y Data Service usando OpenTelemetry y Jaeger.
- **Alertas:** reglas de alerta para errores, latencia, servicio caído, bajo throughput, CPU y memoria.

## 7. Security Pipeline

El pipeline de seguridad se ejecuta con:

```bash
./security-pipeline.sh
```

Herramientas usadas:

| Herramienta | Objetivo |
|---|---|
| TruffleHog | Detección de secretos. |
| Semgrep | Análisis estático de código y configuración. |
| pip-audit | Análisis de dependencias Python. |
| Trivy | Análisis de imágenes Docker. |

El resumen de hallazgos y el plan de remediación se encuentran en:

```text
security-report.md
```

## 8. Respuestas de reflexión

### 1. ¿Cómo detectarías un problema de performance?

Lo detectaría revisando las Golden Signals en Grafana: latencia p95, tasa de requests, porcentaje de errores y saturación de CPU/memoria. Si el p95 supera 500 ms, el throughput baja o aumentan los errores, se revisan métricas en Prometheus, logs en Loki y trazas en Jaeger para ubicar el servicio o span que causa el problema.

### 2. ¿Qué es más importante: latencia o error rate? ¿Por qué?

Ambas son importantes, pero priorizaría el **error rate** porque indica que las solicitudes están fallando. Una latencia alta degrada la experiencia del usuario, pero una tasa alta de errores significa que el servicio no está cumpliendo su función principal. Primero se debe recuperar la disponibilidad y luego optimizar la latencia.

### 3. ¿Cómo escalarías la solución a 10,000 req/s?

Escalaría horizontalmente los microservicios con varias réplicas detrás de un balanceador de carga, agregaría autoscaling, optimizaría timeouts, usaría caché para respuestas frecuentes y separaría componentes críticos. También usaría un Prometheus preparado para alta cardinalidad o una solución escalable como Thanos/Mimir para métricas, Loki distribuido para logs y Jaeger/Tempo con almacenamiento persistente para trazas.

### 4. ¿Qué vulnerabilidades identificaste?

El Security Pipeline identificó advertencias de configuración con Semgrep, vulnerabilidades en dependencias Python con pip-audit y CVEs HIGH/CRITICAL en la imagen `prom/prometheus:v2.51.0` con Trivy. Entre los hallazgos principales están `CVE-2024-41110`, `CVE-2024-45337`, `CVE-2026-33186`, `CVE-2024-24790` y `CVE-2025-68121`.

### 5. ¿Cómo implementarías un circuit breaker?

Implementaría un circuit breaker en el API Gateway para las llamadas hacia Auth Service y Data Service. Si un servicio falla repetidamente o responde lento, el circuito pasa a estado abierto y evita seguir enviando requests por un tiempo. Luego pasa a half-open para probar si el servicio se recuperó. Esto evita cascadas de fallos y mejora la resiliencia del sistema.

## 9. Entregables principales

- Código de los tres microservicios: `api-gateway.py`, `auth-service.py`, `data-service.py`.
- Configuración de monitoreo: `docker-compose-full.yml`, `prometheus.yml`, `alert-rules.yml`, `promtail-config.yml`.
- Dashboards exportados en JSON.
- Security Pipeline: `security-pipeline.sh`.
- Reporte de vulnerabilidades: `security-report.md`.
