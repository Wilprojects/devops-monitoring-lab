# Reporte de Vulnerabilidades y Plan de Remediación

## 1. Objetivo

Este documento resume los resultados del Security Pipeline ejecutado para el proyecto final de monitoreo. El análisis incluye detección de secretos, análisis estático, revisión de dependencias Python y análisis de imagen Docker.

## 2. Herramientas ejecutadas

| Herramienta | Propósito | Reporte generado |
|---|---|---|
| TruffleHog | Detección de secretos | `security-reports/trufflehog-report.json` |
| Semgrep | Análisis estático de código y configuración | `security-reports/semgrep-report.json` |
| pip-audit | Análisis de dependencias Python | `security-reports/pip-audit-report.json` |
| Trivy | Análisis de imagen Docker | `security-reports/trivy-report.json` |

## 3. Consideración sobre datos sensibles

Los reportes JSON generados contienen información técnica del proyecto, paquetes, versiones, nombres de archivos y vulnerabilidades detectadas. No se identificaron rutas absolutas de la PC local, usuarios de Windows, correos personales, contraseñas, tokens ni webhooks visibles.

Este al ser un repositorio de GitHub público solamente se está subiendo el remuen de los reportes en (`security-report.md`) y no se están subiendo los JSON completos de `security-reports/`.

## 4. Resumen general de resultados

| Herramienta | Resultado |
|---|---|
| TruffleHog | No se encontraron secretos. El archivo de reporte quedó vacío. |
| Semgrep | 22 hallazgos tipo `WARNING`. |
| pip-audit | 12 vulnerabilidades detectadas: 11 en `aiohttp` y 1 en `pip`. |
| Trivy | 56 vulnerabilidades HIGH/CRITICAL en `prom/prometheus:v2.51.0`. |

## 5. Resultados de TruffleHog

No se encontraron secretos expuestos en el proyecto.

### Remediación

No requiere acción inmediata. Como buena práctica, mantener archivos `.env`, tokens, webhooks y contraseñas fuera del repositorio usando `.gitignore`.

## 6. Resultados de Semgrep

Semgrep detectó 22 advertencias:

| Archivo | Cantidad | Descripción |
|---|---:|---|
| `app.py` | 2 | Uso de Flask con `debug=True` y `host='0.0.0.0'`. |
| `docker-compose-full.yml` | 12 | Recomendaciones de hardening en contenedores. |
| `docker-compose.yml` | 8 | Recomendaciones de hardening en contenedores. |

### Hallazgos principales

- `app.py` ejecuta Flask con `debug=True`, lo cual puede filtrar información sensible si se usa en producción.
- `app.py` usa `host='0.0.0.0'`, lo cual puede exponer el servicio públicamente.
- Varios servicios Docker no tienen `security_opt: no-new-privileges:true`.
- Varios servicios Docker tienen filesystem raíz escribible.

### Plan de remediación

1. Eliminar `app.py` si ya no se usa en el proyecto final.
2. Si se conserva `app.py`, cambiar `debug=True` por `debug=False`.
3. Evitar `host='0.0.0.0'` en entornos productivos o restringir acceso con red/firewall.
4. Agregar `security_opt: ["no-new-privileges:true"]` en servicios Docker donde sea compatible.
5. Evaluar `read_only: true` en contenedores que no requieran escritura en el filesystem raíz.
6. Reejecutar Semgrep para validar la reducción de hallazgos.

## 7. Resultados de pip-audit

`pip-audit` detectó 12 vulnerabilidades:

| Dependencia | Versión instalada | Vulnerabilidades | Versión corregida sugerida |
|---|---:|---:|---|
| `aiohttp` | 3.13.5 | 11 | 3.14.1 o superior |
| `pip` | 26.1.1 | 1 | 26.1.2 o superior |

### Hallazgos principales

- `aiohttp` presenta vulnerabilidades relacionadas con cookies, redirecciones, manejo de requests, consumo de memoria y posibles ataques DoS.
- `pip` presenta `PYSEC-2026-196 / CVE-2026-8643`, corregido en `26.1.2`.

### Plan de remediación

Actualizar dependencias:

```bash
python -m pip install --upgrade pip
pip install --upgrade aiohttp
```

Luego ejecutar nuevamente:

```bash
pip-audit --format json
```

## 8. Resultados de Trivy

La imagen analizada fue:

```text
prom/prometheus:v2.51.0
```

Resultado:

| Severidad | Cantidad |
|---|---:|
| CRITICAL | 10 |
| HIGH | 46 |
| Total | 56 |

Targets afectados:

| Target | Vulnerabilidades |
|---|---:|
| `bin/prometheus` | 29 |
| `bin/promtool` | 27 |

### CVEs críticas representativas

| CVE | Paquete afectado | Versión instalada | Versión corregida indicada |
|---|---|---|---|
| CVE-2024-41110 | `github.com/docker/docker` | v25.0.3+incompatible | 25.0.6, 26.1.5, 27.1.1 o superior |
| CVE-2024-45337 | `golang.org/x/crypto` | v0.21.0 | v0.31.0 |
| CVE-2026-33186 | `google.golang.org/grpc` | v1.62.1 | v1.79.3 |
| CVE-2024-24790 | `stdlib` | v1.22.1 | Go 1.22.4 o superior |
| CVE-2025-68121 | `stdlib` | v1.22.1 | Go 1.24.13, 1.25.7 o superior |

### Plan de remediación

1. Actualizar la imagen `prom/prometheus:v2.51.0` por una versión más reciente compatible con el laboratorio.
2. Actualizar `docker-compose-full.yml` y `docker-compose.yml` con la nueva versión.
3. Levantar nuevamente el stack de monitoreo.
4. Ejecutar Trivy sobre la nueva imagen:

```bash
trivy image prom/prometheus:<nueva-version> --severity HIGH,CRITICAL --format json
```

5. Comparar el nuevo resultado con el reporte actual y documentar la reducción de CVEs.

## 9. Vulnerabilidad documentada

### CVE-2024-41110

| Campo | Detalle |
|---|---|
| Herramienta | Trivy |
| Imagen afectada | `prom/prometheus:v2.51.0` |
| Componente | `github.com/docker/docker` |
| Versión instalada | `v25.0.3+incompatible` |
| Severidad | CRITICAL |
| Estado | Fixed |
| Versiones corregidas | 25.0.6, 26.1.5, 27.1.1 o superior |

### Descripción

Trivy reporta una vulnerabilidad crítica asociada a Moby/Docker que puede permitir bypass de autorización bajo condiciones específicas cuando se usan plugins de autorización. En este laboratorio, el hallazgo aparece como dependencia incluida dentro de la imagen `prom/prometheus:v2.51.0`.

### Impacto potencial

En un entorno productivo, podría permitir acciones no autorizadas o escalamiento de privilegios si el sistema depende de controles AuthZ afectados. En el laboratorio el riesgo es menor, pero debe documentarse y remediarse actualizando la imagen.

### Remediación específica

1. Revisar una versión más reciente de `prom/prometheus`.
2. Actualizar la imagen en los archivos Docker Compose.
3. Reiniciar el stack.
4. Reejecutar Trivy.
5. Confirmar que `CVE-2024-41110` ya no aparezca o justificar si continúa como dependencia transitiva.

## 10. Security Score

Para el Security Dashboard se usó un score académico simplificado:

- 100 puntos iniciales.
- -20 por cada vulnerabilidad CRITICAL.
- -10 por cada vulnerabilidad HIGH.
- -5 por cada hallazgo Semgrep relevante.
- -20 si se detectan secretos.

Con los resultados actuales:

| Métrica | Cantidad |
|---|---:|
| Secretos detectados | 0 |
| Semgrep WARNING | 22 |
| HIGH | 46 |
| CRITICAL | 10 |

El resultado se normaliza a:

```text
Security Score = 0 / 100
```

Este valor se usa únicamente como métrica visual y académica para el dashboard de seguridad.

## 11. Acciones priorizadas

| Prioridad | Acción |
|---|---|
| Alta | Actualizar la imagen `prom/prometheus:v2.51.0`. |
| Alta | Actualizar `aiohttp` y `pip`. |
| Media | Eliminar o corregir `app.py` si no forma parte del proyecto final. |
| Media | Agregar hardening Docker: `no-new-privileges` y filesystem read-only donde aplique. |
| Baja | Reejecutar el pipeline y actualizar el dashboard Security con los nuevos resultados. |
