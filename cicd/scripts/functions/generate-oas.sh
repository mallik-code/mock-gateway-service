#!/usr/bin/env bash

function generate-oas() {
  export PYTHONUNBUFFERED=1

  echo "INSTALLING APP REQUIREMENTS..."
  pip install -r requirements.txt
  echo "INSTALLED APP REQUIREMENTS"

  export PYTHONPATH="$(pwd)"
  export PATH="$PYTHONPATH/venv/bin:$PATH"

  echo "GENERATING OPENAPI SPECIFICATION..."
  python app/dump_oas.py
  echo "GENERATED OPENAPI SPECIFICATION"
}
