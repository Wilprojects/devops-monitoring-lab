#!/bin/bash

echo "=== Security Pipeline ==="

mkdir -p security-reports

# 1. Secret detection
echo "[1/4] Scanning for secrets..."
docker run --rm -v "$PWD:/project" trufflesecurity/trufflehog:latest filesystem /project --json | tee security-reports/trufflehog-report.json

# 2. SAST
echo "[2/4] Running SAST..."
semgrep --config=auto --json | tee security-reports/semgrep-report.json

# 3. Dependency scanning
echo "[3/4] Scanning dependencies..."
pip-audit --format json | tee security-reports/pip-audit-report.json

# 4. Container scanning
echo "[4/4] Scanning Docker images..."
trivy image prom/prometheus:v2.51.0 --severity HIGH,CRITICAL --format json | tee security-reports/trivy-report.json

echo "=== Security scan complete ==="