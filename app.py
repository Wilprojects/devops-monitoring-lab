from flask import Flask, jsonify, request
from prometheus_client import Counter, Histogram, Gauge, generate_latest
import time
import random

# OpenTelemetry + Jaeger
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.instrumentation.flask import FlaskInstrumentor

app = Flask(__name__)

# =====================================================
# Configuración Jaeger
# =====================================================

trace.set_tracer_provider(TracerProvider())

FlaskInstrumentor().instrument_app(app)

tracer = trace.get_tracer(__name__)

# =====================================================
# Métricas Prometheus
# =====================================================

http_requests_total = Counter(
    'http_requests_total',
    'Total de requests HTTP',
    ['method', 'endpoint', 'status']
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'Duración de requests HTTP',
    ['method', 'endpoint']
)

active_users = Gauge(
    'active_users',
    'Número de usuarios activos'
)

http_errors_total = Counter(
    'http_errors_total',
    'Total de errores HTTP',
    ['status_code']
)

# =====================================================
# Home
# =====================================================

@app.route('/')
def home():

    with tracer.start_as_current_span("home-endpoint"):

        start_time = time.time()

        time.sleep(random.uniform(0.01, 0.1))

        response = jsonify({
            'message': 'API funcionando',
            'version': '1.0'
        })

        duration = time.time() - start_time

        http_requests_total.labels(
            method='GET',
            endpoint='/',
            status='200'
        ).inc()

        http_request_duration_seconds.labels(
            method='GET',
            endpoint='/'
        ).observe(duration)

        return response

# =====================================================
# Usuarios
# =====================================================

@app.route('/api/users', methods=['GET', 'POST'])
def users():

    with tracer.start_as_current_span("users-endpoint"):

        start_time = time.time()

        with tracer.start_as_current_span("database-query"):
            time.sleep(random.uniform(0.05, 0.3))

        if request.method == 'GET':

            active_users.set(random.randint(50, 200))

            response = jsonify({
                'users': ['alice', 'bob', 'charlie']
            })

            status = '200'

        else:

            response = jsonify({
                'message': 'Usuario creado',
                'id': 123
            })

            status = '201'

        duration = time.time() - start_time

        http_requests_total.labels(
            method=request.method,
            endpoint='/api/users',
            status=status
        ).inc()

        http_request_duration_seconds.labels(
            method=request.method,
            endpoint='/api/users'
        ).observe(duration)

        return response, int(status)

# =====================================================
# Órdenes
# =====================================================

@app.route('/api/orders', methods=['GET'])
def orders():

    with tracer.start_as_current_span("orders-endpoint"):

        start_time = time.time()

        with tracer.start_as_current_span("database-query"):
            time.sleep(random.uniform(0.02, 0.15))

        with tracer.start_as_current_span("business-logic"):
            time.sleep(random.uniform(0.01, 0.05))

        if random.random() < 0.2:

            http_errors_total.labels(
                status_code='500'
            ).inc()

            http_requests_total.labels(
                method='GET',
                endpoint='/api/orders',
                status='500'
            ).inc()

            return jsonify({
                'error': 'Error interno del servidor'
            }), 500

        response = jsonify({
            'orders': [1, 2, 3]
        })

        duration = time.time() - start_time

        http_requests_total.labels(
            method='GET',
            endpoint='/api/orders',
            status='200'
        ).inc()

        http_request_duration_seconds.labels(
            method='GET',
            endpoint='/api/orders'
        ).observe(duration)

        return response

# =====================================================
# Error 404
# =====================================================

@app.route('/not-found')
def not_found():

    http_errors_total.labels(
        status_code='404'
    ).inc()

    http_requests_total.labels(
        method='GET',
        endpoint='/not-found',
        status='404'
    ).inc()

    return jsonify({
        'error': 'Not found'
    }), 404

# =====================================================
# Endpoint lento
# =====================================================

@app.route('/slow')
def slow():

    with tracer.start_as_current_span("slow-endpoint"):

        with tracer.start_as_current_span("database-query"):
            time.sleep(0.5)

        with tracer.start_as_current_span("external-api-call"):
            time.sleep(0.3)

        return jsonify({
            'message': 'Proceso completado'
        })

# =====================================================
# Métricas Prometheus
# =====================================================

@app.route('/metrics')
def metrics():
    return generate_latest()

# =====================================================
# Main
# =====================================================

if __name__ == '__main__':

    print("🚀 API iniciada en http://localhost:5000")
    print("📊 Métricas: http://localhost:5000/metrics")
    print("🔍 Jaeger UI: http://localhost:16686")

    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )
