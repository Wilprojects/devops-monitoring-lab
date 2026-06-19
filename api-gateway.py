from flask import Flask, jsonify, request
import requests
from prometheus_client import Counter, Histogram, generate_latest
import logging
import json
import uuid
import os
from datetime import datetime, timezone
from opentelemetry import trace
from opentelemetry.propagate import inject, extract
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

app = Flask(__name__)

SERVICE_NAME = "api-gateway"

resource = Resource.create({
    "service.name": SERVICE_NAME
})

provider = TracerProvider(resource=resource)

otlp_exporter = OTLPSpanExporter(
    endpoint="http://localhost:4318/v1/traces"
)

provider.add_span_processor(
    BatchSpanProcessor(otlp_exporter)
)

trace.set_tracer_provider(provider)

tracer = trace.get_tracer(SERVICE_NAME)

# Metrics
requests_total = Counter('gateway_requests_total', 'Total requests', ['endpoint', 'status'])
request_duration = Histogram('gateway_request_duration_seconds', 'Request duration')

#Business Metrics
business_success_total = Counter('business_success_total', 'Total successful business flow requests')
business_unauthorized_total = Counter('business_unauthorized_total', 'Total unauthorized business flow requests')
business_errors_total = Counter('business_errors_total', 'Total failed business flow requests')

#Logging
os.makedirs("logs", exist_ok=True)

class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "service": SERVICE_NAME,
            "request_id": getattr(record, "request_id", "N/A"),
            "message": record.getMessage()
        }

        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_record)

logger = logging.getLogger(SERVICE_NAME)
logger.setLevel(logging.INFO)
logger.handlers.clear()

file_handler = logging.FileHandler("logs/api-gateway.log")
file_handler.setFormatter(JsonFormatter())
logger.addHandler(file_handler)

console_handler = logging.StreamHandler()
console_handler.setFormatter(JsonFormatter())
logger.addHandler(console_handler)


def get_request_id():
    return request.headers.get("X-Request-ID", str(uuid.uuid4()))

@app.route('/api/data')
@request_duration.time()
def get_data():
    request_id = get_request_id()
    log_extra = {"request_id": request_id}

    parent_context = extract(request.headers)

    with tracer.start_as_current_span("api-gateway-get-data", context=parent_context):
        try:
            logger.info("Received request /api/data", extra=log_extra)

            headers = {
                "X-Request-ID": request_id
            }

            inject(headers)

            with tracer.start_as_current_span("call-auth-service"):
                logger.info("Calling Auth Service", extra=log_extra)
                auth_resp = requests.get(
                    'http://localhost:5001/validate',
                    headers=headers,
                    timeout=1
                )

            if auth_resp.status_code != 200:
                requests_total.labels(endpoint='/api/data', status='401').inc()
                business_unauthorized_total.inc()
                logger.warning("Unauthorized request", extra=log_extra)
                return jsonify({'error': 'Unauthorized'}), 401

            with tracer.start_as_current_span("call-data-service"):
                logger.info("Calling Data Service", extra=log_extra)
                data_resp = requests.get(
                    'http://localhost:5002/data',
                    headers=headers,
                    timeout=1
                )

            requests_total.labels(endpoint='/api/data', status='200').inc()
            business_success_total.inc()
            logger.info("Successfully served /api/data", extra=log_extra)
            return data_resp.json()

        except Exception as e:
            requests_total.labels(endpoint='/api/data', status='500').inc()
            business_errors_total.inc()
            logger.error(f"Error in /api/data: {str(e)}", extra=log_extra)
            return jsonify({'error': str(e)}), 500

@app.route('/metrics')
def metrics():
    return generate_latest()

if __name__ == '__main__':
    app.run(port=5000)