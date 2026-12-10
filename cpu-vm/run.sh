#!/usr/bin/env bash
# run.sh - start the web application, or run the benchmark.
#
#   ./run.sh                    start the Flask app on port 5000 (gunicorn)
#   ./run.sh benchmark [args]   run benchmark.py (e.g. ./run.sh benchmark --repeats 5)
#   ./run.sh verify             run verify_environment.py
#
# Environment variables: PORT (default 5000), HOST (default 0.0.0.0),
#                        DATASET_DIR (default ../dataset/<cpu|gpu>-images)
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f .venv/bin/activate ]; then
    echo "ERROR: virtual environment not found. Run ./install.sh first." >&2
    exit 1
fi
# shellcheck disable=SC1091
source .venv/bin/activate

case "${1:-app}" in
    benchmark)
        shift
        exec python benchmark.py "$@"
        ;;
    verify)
        exec python verify_environment.py
        ;;
    app)
        if ! python verify_environment.py > /tmp/verify-env.log 2>&1; then
            cat /tmp/verify-env.log
            echo "ERROR: environment check failed - see above. Not starting the application." >&2
            exit 1
        fi
        PORT="${PORT:-5000}"
        HOST="${HOST:-0.0.0.0}"
        PUBLIC_IP="$(curl -s --max-time 3 -H Metadata:true \
            'http://169.254.169.254/metadata/instance/network/interface/0/ipv4/ipAddress/0/publicIpAddress?api-version=2021-02-01&format=text' || true)"
        echo "Starting application on ${HOST}:${PORT} (stop with Ctrl+C)"
        echo "  via SSH tunnel : http://localhost:${PORT}"
        [ -n "${PUBLIC_IP}" ] && echo "  via public IP  : http://${PUBLIC_IP}:${PORT}  (only if the NSG allows your IP)"
        # One worker process = one copy of the model; jobs run one at a time.
        exec gunicorn --workers 1 --threads 8 --timeout 900 \
            --bind "${HOST}:${PORT}" --access-logfile - app:app
        ;;
    *)
        echo "Usage: ./run.sh [app|benchmark|verify]" >&2
        exit 1
        ;;
esac
