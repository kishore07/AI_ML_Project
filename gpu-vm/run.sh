#!/usr/bin/env bash
# run.sh - start the web application, or run the benchmark.
#
#   ./run.sh                    start the Flask app on port 5000
#   ./run.sh benchmark [args]   run benchmark.py (e.g. ./run.sh benchmark --repeats 5)
#   ./run.sh verify             run verify_environment.py
#
# Google Colab: run from gpu-vm/ in a GPU runtime. The script detects Colab,
# uses its active Python environment (no .venv required), and starts Flask's
# built-in server. Open the printed proxy URL from a separate notebook cell.
# Set COLAB=1 to force Colab mode, or COLAB=0 to disable auto-detection.
#
# Environment variables: PORT (default 5000), HOST (default 0.0.0.0),
#                        DATASET_DIR (default ../dataset/<cpu|gpu>-images)
set -euo pipefail
cd "$(dirname "$0")"

# Colab's managed Python environment already contains a CUDA-enabled PyTorch
# build. Do not create/activate a virtualenv or replace that build here.
IS_COLAB="${COLAB:-}"
if [ -z "$IS_COLAB" ]; then
    if python -c 'import google.colab' >/dev/null 2>&1; then
        IS_COLAB=1
    else
        IS_COLAB=0
    fi
fi

if [ "$IS_COLAB" = "1" ] || [ "$IS_COLAB" = "true" ]; then
    PYTHON="${PYTHON:-python}"
    echo "Using Google Colab's active Python environment."
else
    if [ ! -f .venv/bin/activate ]; then
        echo "ERROR: virtual environment not found. Run ./install.sh first (or use COLAB=1 in Colab)." >&2
        exit 1
    fi
    # shellcheck disable=SC1091
    source .venv/bin/activate
    PYTHON="${PYTHON:-python}"
fi

case "${1:-app}" in
    benchmark)
        shift
        exec "$PYTHON" benchmark.py "$@"
        ;;
    verify)
        exec "$PYTHON" verify_environment.py
        ;;
    app)
        if ! "$PYTHON" verify_environment.py > /tmp/verify-env.log 2>&1; then
            cat /tmp/verify-env.log
            echo "ERROR: environment check failed - see above. Not starting the application." >&2
            exit 1
        fi
        PORT="${PORT:-5000}"
        HOST="${HOST:-0.0.0.0}"
        if [ "$IS_COLAB" = "1" ] || [ "$IS_COLAB" = "true" ]; then
            echo "Starting application on ${HOST}:${PORT} (stop the cell with its stop button)."
            echo "In another Colab cell, open the app with:"
            echo "  from google.colab.output import eval_js"
            echo "  print(eval_js('google.colab.kernel.proxyPort(${PORT})'))"
            # Colab manages its own Python environment; using its development
            # server avoids requiring/installing a separate gunicorn process.
            exec "$PYTHON" app.py
        fi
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
