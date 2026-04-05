#!/usr/bin/env bash
# DevAgent one-time setup script
set -euo pipefail

echo "==> DevAgent setup"

# 1. Check Python
python_version=$(python3 --version 2>&1 | awk '{print $2}')
major_minor=$(echo "$python_version" | cut -d. -f1,2)
required="3.11"
if ! python3 -c "import sys; assert sys.version_info >= (3, 9)" 2>/dev/null; then
  echo "ERROR: Python 3.9+ required (found $python_version)"
  exit 1
fi
echo "  Python $python_version — OK"

# 2. Check Ollama
if ! command -v ollama &>/dev/null; then
  echo ""
  echo "  Ollama not found. Install from https://ollama.com/download"
  echo "  Then re-run this script."
  exit 1
fi
echo "  Ollama — OK"

# 3. Pull required models
echo "==> Pulling Ollama models (this may take a while on first run)..."
ollama pull deepseek-coder:6.7b
ollama pull nomic-embed-text
echo "  Models ready"

# 4. Create virtual environment
if [ ! -d ".venv" ]; then
  echo "==> Creating virtual environment..."
  python3 -m venv .venv
fi
source .venv/bin/activate

# 5. Install package
echo "==> Installing devagent..."
pip install -q --upgrade pip
pip install -q -e "."
echo "  devagent installed"

# 6. Copy .env if missing
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "  Created .env from .env.example — edit it to customize"
fi

echo ""
echo "Setup complete!"
echo ""
echo "Next steps:"
echo "  source .venv/bin/activate"
echo "  devagent status                              # verify everything works"
echo "  devagent index ~/your/terraform/repo --label terraform"
echo "  devagent index ~/your/lambdas --label lambda"
echo "  devagent tf scaffold 'S3 bucket with versioning and KMS encryption'"
echo "  devagent chat"
