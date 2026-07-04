#!/bin/bash
# Shell startup script for Crypto Prediction Agents

set -e

echo -e "\033[0;36m=============================================\033[0m"
echo -e "\033[0;36mStarting Crypto Prediction Agents...\033[0m"
echo -e "\033[0;36m=============================================\033[0m"

# 1. Check for Python
if command -v python3 &>/dev/null; then
    echo -e "\033[0;32m[INFO] Python 3 found.\033[0m"
else
    echo -e "\033[0;31m[ERROR] Python 3.12 or higher is required but was not found.\033[0m"
    exit 1
fi

# 2. Check for .env file
if [ ! -f .env ]; then
    echo -e "\033[0;33m[INFO] Copying .env.example to .env...\033[0m"
    cp .env.example .env
fi

# 3. Create virtual environment if it doesn't exist
if [ ! -d .venv ]; then
    echo -e "\033[0;33m[INFO] Creating virtual environment (.venv)...\033[0m"
    python3 -m venv .venv
fi

# 4. Activate virtual environment and install packages
echo -e "\033[0;33m[INFO] Installing dependencies...\033[0m"
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# 5. Start dev server
echo -e "\033[0;32m[INFO] Launching FastAPI Dev Server on http://localhost:8000\033[0m"
uvicorn app.main:app --reload
