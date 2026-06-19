from flask import Flask, jsonify, request
from prometheus_client import Counter, generate_latest
import logging
import random
import json
import uuid
import os
from datetime import datetime, timezone
from opentelemetry import trace
from opentelemetry.propagate import extract
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

app = Flask(__name__)

SERVICE_NAME = "auth-service"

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


requests_total = Counter('auth_requests_total', 'Total auth requests', ['status'])

# Business Metrics
auth_success_total = Counter('auth_success_total', 'Total successful auth validations')
auth_failed_total = Counter('auth_failed_total', 'Total failed auth validations')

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

file_handler = logging.FileHandler("logs/auth-service.log")
file_handler.setFormatter(JsonFormatter())
logger.addHandler(file_handler)

console_handler = logging.StreamHandler()
console_handler.setFormatter(JsonFormatter())
logger.addHandler(console_handler)


def get_request_id():
    return request.headers.get("X-Request-ID", str(uuid.uuid4()))


@app.route('/validate')
def validate():
    request_id = get_request_id()
    log_extra = {"request_id": request_id}

    parent_context = extract(request.headers)

    with tracer.start_as_current_span("auth-validate", context=parent_context):
        logger.info("Auth validation request received", extra=log_extra)

        if random.random() < 0.9:
            requests_total.labels(status='200').inc()
            auth_success_total.inc()
            logger.info("Auth validation successful", extra=log_extra)
            return jsonify({'valid': True, 'user_id': 123})
        else:
            requests_total.labels(status='401').inc()
            auth_failed_total.inc()
            logger.warning("Auth validation failed", extra=log_extra)
            return jsonify({'valid': False}), 401

@app.route('/metrics')
def metrics():
    return generate_latest()

if __name__ == '__main__':
    app.run(port=5001)