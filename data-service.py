from flask import Flask, jsonify, request
from prometheus_client import Counter, Histogram, generate_latest
import logging
import time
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

SERVICE_NAME = "data-service"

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



requests_total = Counter('data_requests_total', 'Total data requests')
query_duration = Histogram('data_query_duration_seconds', 'Query duration')

# Bussiness Metrics
data_items_returned_total = Counter('data_items_returned_total', 'Total number of data items returned')
data_queries_success_total = Counter('data_queries_success_total', 'Total successful simulated database queries')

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

file_handler = logging.FileHandler("logs/data-service.log")
file_handler.setFormatter(JsonFormatter())
logger.addHandler(file_handler)

console_handler = logging.StreamHandler()
console_handler.setFormatter(JsonFormatter())
logger.addHandler(console_handler)


def get_request_id():
    return request.headers.get("X-Request-ID", str(uuid.uuid4()))

@app.route('/data')
def get_data():
    request_id = get_request_id()
    log_extra = {"request_id": request_id}

    parent_context = extract(request.headers)

    with tracer.start_as_current_span("data-service-query", context=parent_context):
        logger.info("Data request received", extra=log_extra)

        with tracer.start_as_current_span("database-query"):
            with query_duration.time():
                logger.info("Starting simulated database query", extra=log_extra)
                time.sleep(random.uniform(0.1, 0.5))
                logger.info("Finished simulated database query", extra=log_extra)

        requests_total.inc()
        data_queries_success_total.inc()
        data_items_returned_total.inc(3)

        logger.info("Data retrieved successfully", extra=log_extra)
        return jsonify({
            'data': ['item1', 'item2', 'item3'],
            'count': 3
        })

@app.route('/metrics')
def metrics():
    return generate_latest()

if __name__ == '__main__':
    app.run(port=5002)