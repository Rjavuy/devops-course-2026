#!/usr/bin/env bash
# Collect PromQL snapshots for one experiment phase.
# Usage: collect.sh <baseline|during|after|incident|restored|after-restart>
set -eo pipefail

phase="$1"
PROM="${PROM:-http://127.0.0.1:9090}"
out="artifacts"
mkdir -p "$out"

q() { curl -fsS -G "$PROM/api/v1/query" --data-urlencode "query=$1"; }

q 'up' > "$out/promql-$phase-up.json"
q '100 * (1 - avg(rate(node_cpu_seconds_total{job="node",mode="idle"}[1m])))' \
  > "$out/promql-$phase-vm-cpu.json"
q '100 * (1 - node_memory_MemAvailable_bytes{job="node"} / node_memory_MemTotal_bytes{job="node"})' \
  > "$out/promql-$phase-vm-ram.json"
q '100 * sum by (name) (rate(container_cpu_usage_seconds_total{job="cadvisor",name!=""}[1m]))' \
  > "$out/promql-$phase-container-cpu.json"
q 'sum by (name) (container_memory_working_set_bytes{job="cadvisor",name!=""}) / 1024 / 1024' \
  > "$out/promql-$phase-container-ram.json"

{
  echo "phase=$phase"
  echo "== up =="
  jq -r '.data.result[]? | "\(.metric.job)=\(.value[1])"' "$out/promql-$phase-up.json"
  echo "== VM CPU, % =="
  jq -r '.data.result[0].value[1]? // "no data"' "$out/promql-$phase-vm-cpu.json"
  echo "== VM RAM, % =="
  jq -r '.data.result[0].value[1]? // "no data"' "$out/promql-$phase-vm-ram.json"
  echo "== container CPU, % =="
  jq -r '.data.result[]? | "\(.metric.name)=\(.value[1])"' "$out/promql-$phase-container-cpu.json"
  echo "== container RAM, MiB =="
  jq -r '.data.result[]? | "\(.metric.name)=\(.value[1])"' "$out/promql-$phase-container-ram.json"
} | tee "$out/promql-$phase-summary.txt"
