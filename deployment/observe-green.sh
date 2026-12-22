#!/usr/bin/env bash
# Sonde éphémère du runner Linux, sans port Prometheus publié.
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${REVISION:?}" =~ ^ca-onmt-ai--s[a-f0-9]{8}-[0-9]+-1$ ]]
[[ "$1" == "$REVISION.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io" ]]
umask 077
tmp="$(mktemp -d /dev/shm/onmt-observe.XXXXXXXX)"
net="onmt-green-$GITHUB_RUN_ID"
cleanup() {
    docker rm -f "$net-grafana" "$net-prom" >/dev/null 2>&1 || true
    docker network rm "$net" >/dev/null 2>&1 || true
    rm -rf -- "$tmp"
}
docker network create "$net" >/dev/null
trap cleanup EXIT
printf %s "${ONMT_DEMO_USER:?}" > "$tmp/user"
printf %s "${ONMT_DEMO_PASSWORD:?}" > "$tmp/password"
unset ONMT_DEMO_USER ONMT_DEMO_PASSWORD
cat > "$tmp/prom.yml" <<EOF
global:
  scrape_interval: 15s
  scrape_timeout: 10s
scrape_configs:
  - job_name: onmt
    scheme: https
    follow_redirects: false
    basic_auth:
      username_file: /probe/user
      password_file: /probe/password
    static_configs:
      - targets: ['$1']
EOF
export GF_SECURITY_ADMIN_PASSWORD
GF_SECURITY_ADMIN_PASSWORD="$(openssl rand -hex 24)"
printf 'user = "admin:%s"\n' "$GF_SECURITY_ADMIN_PASSWORD" > "$tmp/auth"
docker run -d --name "$net-grafana" --network "$net" -p 127.0.0.1:13000:3000 \
    -e GF_ANALYTICS_REPORTING_ENABLED=false -e GF_ANALYTICS_CHECK_FOR_UPDATES=false -e GF_ANALYTICS_CHECK_FOR_PLUGIN_UPDATES=false \
    -e GF_SECURITY_ADMIN_PASSWORD -e GF_AUTH_ANONYMOUS_ENABLED=false -e GF_USERS_ALLOW_SIGN_UP=false \
    -v "$PWD/monitoring/grafana/provisioning:/etc/grafana/provisioning:ro" \
    -v "$PWD/monitoring/grafana/dashboards:/etc/grafana/dashboards:ro" grafana/grafana:12.3.3 >/dev/null
unset GF_SECURITY_ADMIN_PASSWORD
base=http://127.0.0.1:13000/api
curl --retry 15 --retry-all-errors --retry-delay 2 --max-time 4 -fsS -K "$tmp/auth" \
    "$base/dashboards/uid/onmt-app" | jq -e '.dashboard.panels | length > 0'
[[ "$(curl -s -o /dev/null -w '%{http_code}' "$base/dashboards/uid/onmt-app")" == 401 ]]
mkdir "$tmp/probe"
mv "$tmp"/{user,password,prom.yml} "$tmp/probe/"
docker run -d --name "$net-prom" --network "$net" --network-alias prometheus \
    --user "$(id -u):$(id -g)" -v "$tmp/probe:/probe:ro" prom/prometheus:v3.5.1 \
    --config.file=/probe/prom.yml --storage.tsdb.path=/tmp/data >/dev/null
query='(up{job="onmt"} == 1) and on(job,instance) (onmt_chat_responses_total{statut="ok"} > 0) and on(job,instance) (onmt_pdf_duration_seconds_count{issue="succes"} > 0)'
for attempt in {1..12}; do
    if curl -fsS --max-time 5 -K "$tmp/auth" --data-urlencode "query=$query" \
        "$base/datasources/proxy/uid/onmt-prom/api/v1/query" |
        jq -e '.status=="success" and (.data.result | length == 1)' >/dev/null; then
        echo "Grafana authentifié : Green disponible, chat et PDF observés via Prometheus"
        exit 0
    fi
    sleep 5
done
exit 1
