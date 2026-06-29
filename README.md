# Crypto Prediction Agents Backend System

A production-grade, collaborative multi-agent crypto prediction and risk management system built on a custom async Hermes framework.

[![CI](https://github.com/your-username/crypto-prediction-agents/actions/workflows/ci.yml/badge.svg)](https://github.com/your-username/crypto-prediction-agents/actions/workflows/ci.yml)
[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=flat&logo=fastapi)](https://fastapi.tiangolo.com)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg?logo=python)](https://python.org)
[![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker)](https://www.docker.com)

---

##  Architecture Overview

The system features multiple collaborating Hermes-style agents working sequentially to ingest market data, predict trend directions, manage exposure risk, synthesize decisions, and continuously optimize agent execution prompts based on trade feedback.

```mermaid
graph TD
    User([User Request]) --> |POST /predict| SO[Scaling Orchestrator]
    
    subgraph Agents [Collaborative Agent Core]
        MA[Market Data Agent] --> |OHLCV DataFrame| PA[Prediction Agent]
        SA[Search Agent] --> |Yes/No Market Odds| DA[Decision Agent]
        PA --> |Trend Forecast| RA[Risk Management Agent]
        RA --> |Optimal Position Size| DA
        DA --> |BUY / SELL / SKIP| FA[Feedback Agent]
    end
    
    SO --> MA
    SO --> SA
    SO --> PA
    SO --> RA
    SO --> DA
    
    FA --> |Resolve Outcomes| MS[(Memory Store)]
    FA --> |Dynamic Prompt Optimization| Agents
    
    DA --> |Ensemble Recommendation| User
```

---

##  Key Features

1. **Hierarchical Prediction Cascade**: Predicts price movement over a 1-minute window, using the prediction to improve the 5-minute trend prediction, which is subsequently aggregated to forecast the 15-minute directional target.
2. **Internal Arbitrage Detector**: Compares the 15-minute prediction direction against three sequential 5-minute predictions, detecting inconsistencies and flagging potential arbitrage anomalies.
3. **Kelly Criterion Risk Engine**: Evaluates expected value (EV) and computes optimal position sizes based on prediction probability and prediction market odds. Sizes are automatically scaled using a half-Kelly metric and clamped to configurable maximum risk thresholds.
4. **Confidence Ensemble**: Consolidation of Kronos model probability, Polymarket consensus, Kalshi consensus, and historical agent accuracy.
5. **Self-Improving Feedback Loop**: The Feedback Agent records execution metrics, resolves trades once timeframes elapse, and issues dynamic prompt adjustments back to active agents to adapt to shifting market regimes.
6. **Robust Infrastructure**: Features async-first execution, rate limiting (`aiolimiter`), retry policies (`tenacity`), in-memory TTL caching (`AsyncCache`), and structured JSON logging (`loguru`).

---

##  Setup & Installation

### Prerequisites
- Python 3.12+
- Docker & Docker Compose (optional)

### Configuration
Create a `.env` file in the root directory (based on `.env.example`):

```bash
# API Keys
OPENROUTER_API_KEY=your_openrouter_api_key_here
APIFY_TOKEN=your_apify_token_here

# Direct Prediction Market Endpoints
POLYMARKET_API=https://gamma-api.polymarket.com
KALSHI_API=https://api.elections.kalshi.com/trade-api/v2

# Configuration
LOG_LEVEL=INFO
MAX_RISK_PERCENT=10.0
BANKROLL=10000.0
CACHE_TTL=300
```

### Running Locally

1. **Option 1: Using the Startup Scripts (Recommended)**
   - **Windows (PowerShell)**:
     ```powershell
     ./scripts/start.ps1
     ```
   - **Linux / macOS (Bash)**:
     ```bash
     chmod +x scripts/start.sh
     ./scripts/start.sh
     ```

2. **Option 2: Manual Setup**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

### Running with Docker

Run the entire stack (FastAPI Backend + Redis cache) with a single command:

```bash
docker compose up --build -d
```

---

##  API Documentation

Interactive API docs will be available at:
- Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- ReDoc: [http://localhost:8000/redoc](http://localhost:8000/redoc)

### Key Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/predict` | Runs the full cascade prediction & risk assessment |
| `POST` | `/predict/btc` | Convenience endpoint to predict Bitcoin |
| `POST` | `/predict/eth` | Convenience endpoint to predict Ethereum |
| `GET` | `/markets` | Retrieves active markets for Polymarket & Kalshi |
| `GET` | `/history` | Gets history of trading decisions |
| `GET` | `/feedback` | Retrieves current win rates, EV, and resolved feedback logs |
| `GET` | `/health` | Uptime check, active agent state, and performance metrics |

---

##  Testing & Code Quality

Run the test suite:
```bash
pytest --cov=app tests/
```

Run linter and formatting checks:
```bash
ruff check app/ tests/
```

---

## 🔮 Future Improvements

1. **Dynamic Kelly Scaling**: Scale Kelly sizing according to historical win rate and precision scores calculated by the Feedback Agent.
2. **On-Chain Arbitrage Execution**: Add execution bridges to Polymarket (via Polygon CLOB API) and Kalshi API to automate binary option positioning.
3. **Advanced Kronos Fine-tuning**: Fine-tune the pre-trained `Kronos-small` model weights directly on high-frequency cryptocurrency tick logs.
