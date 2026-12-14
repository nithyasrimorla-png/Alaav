#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sam build --use-container -t infra/template.yaml
sam deploy --config-file infra/samconfig.toml
