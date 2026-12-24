#!/usr/bin/env bash
# Cross-language interoperability matrix for Docker images built from docker/Dockerfile.*.
# Every selected client is run against every selected server and the client log must
# show both the HELLO/BONJOUR handshake and an application-level PING/PONG round-trip.
set -euo pipefail

ALL_LANGUAGES=(cpp rust java go csharp python nodejs dart kotlin swift php ts)
SERVERS="cpp,rust,java,go,csharp,python,nodejs,dart,kotlin,swift,php,ts"
CLIENTS="cpp,rust,java,go,csharp,python,nodejs,dart,kotlin,swift,php,ts"
OUTPUT="interop-results.json"
PORT="${WS_PORT:-9898}"
TIMEOUT="${WS_INTEROP_TIMEOUT:-10}"
IMAGE_TAG="${IMAGE_TAG:-1.0.0}"
SERVER_NAME="ws_interop_server"
CLIENT_NAME="ws_interop_client"

while [[ $# -gt 0 ]]; do
  case "$1" in
    -s | --servers) SERVERS="$2"; shift 2 ;;
    -c | --clients) CLIENTS="$2"; shift 2 ;;
    -o | --output) OUTPUT="$2"; shift 2 ;;
    -t | --timeout) TIMEOUT="$2"; shift 2 ;;
    -h | --help)
      echo "Usage: $0 [-s SERVERS] [-c CLIENTS] [-o OUTPUT] [-t TIMEOUT]"
      echo "  -s, --servers  Comma-separated server languages (default: all 12)"
      echo "  -c, --clients  Comma-separated client languages (default: all 12)"
      echo "  -o, --output   JSON result file (default: interop-results.json)"
      echo "  -t, --timeout  Per-client run timeout in seconds (default: 10)"
      exit 0
      ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

IFS=',' read -r -a server_list <<< "$SERVERS"
IFS=',' read -r -a client_list <<< "$CLIENTS"

for language in "${server_list[@]}" "${client_list[@]}"; do
  known=0
  for candidate in "${ALL_LANGUAGES[@]}"; do
    if [[ "$language" == "$candidate" ]]; then known=1; break; fi
  done
  if [[ $known -eq 0 ]]; then
    echo "Unknown language: $language" >&2
    exit 2
  fi
done

tmp_results=$(mktemp)
trap 'rm -f "$tmp_results"; docker rm -f "$SERVER_NAME" "$CLIENT_NAME" >/dev/null 2>&1 || true' EXIT

image_name() {
  local language="$1" component="$2"
  if [[ "$language" == "nodejs" ]]; then
    echo "feuyeux/ws_${component}_node:${IMAGE_TAG}"
  else
    echo "feuyeux/ws_${component}_${language}:${IMAGE_TAG}"
  fi
}

failures=0
total=0
for server in "${server_list[@]}"; do
  docker rm -f "$SERVER_NAME" >/dev/null 2>&1 || true
  ready=0
  if docker run -d --rm --name "$SERVER_NAME" -p "${PORT}:${PORT}" "$(image_name "$server" server)" >/dev/null; then
    for _ in $(seq 1 30); do
      if (echo >/dev/tcp/127.0.0.1/"$PORT") 2>/dev/null; then ready=1; break; fi
      sleep 1
    done
  fi
  if [[ $ready -ne 1 ]]; then
    echo "Server $server did not become ready on port $PORT" >&2
  fi

  for client in "${client_list[@]}"; do
    total=$((total + 1))
    status=failed
    log_file=$(mktemp)
    rc=1
    if [[ $ready -eq 1 ]]; then
      set +e
      timeout "$TIMEOUT" docker run --rm --name "$CLIENT_NAME" \
        --add-host=host.docker.internal:host-gateway \
        -e WS_SERVER=host.docker.internal -e WS_PORT="$PORT" \
        "$(image_name "$client" client)" >"$log_file" 2>&1
      rc=$?
      set -e
    fi
    # The WebSocket clients stay connected until stopped, so a timeout is the expected
    # outcome once the handshake and heartbeat have been observed in their logs.
    if [[ $rc -eq 0 || $rc -eq 124 ]] \
      && grep -qi "bonjour" "$log_file" \
      && grep -qi "pong" "$log_file" \
      && ! grep -qiE 'fatal|panic|unhandled|connection refused' "$log_file"; then
      status=passed
    fi
    if [[ "$status" != "passed" ]]; then
      failures=$((failures + 1))
      echo "FAIL: $client client -> $server server" >&2
      tail -n 10 "$log_file" >&2 || true
    else
      echo "PASS: $client client -> $server server"
    fi
    docker rm -f "$CLIENT_NAME" >/dev/null 2>&1 || true
    printf '%s\t%s\t%s\n' "$server" "$client" "$status" >> "$tmp_results"
    rm -f "$log_file"
  done

  docker rm -f "$SERVER_NAME" >/dev/null 2>&1 || true
done

{
  echo '{"results":['
  first=1
  while IFS=$'\t' read -r server client status; do
    if [[ $first -eq 0 ]]; then echo ','; fi
    first=0
    printf '{"server":"%s","client":"%s","status":"%s"}' "$server" "$client" "$status"
  done < "$tmp_results"
  echo ']}'
} > "$OUTPUT"

echo "Interop matrix: $((total - failures)) passed, $failures failed ($total total)"
if [[ $failures -gt 0 ]]; then
  exit 1
fi
exit 0
