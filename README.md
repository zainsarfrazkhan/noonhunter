# 🛒 NoonHunter

```
███╗   ██╗ ██████╗  ██████╗ ███╗   ██╗    ██╗  ██╗██╗   ██╗███╗   ██╗████████╗███████╗██████╗
████╗  ██║██╔═══██╗██╔═══██╗████╗  ██║    ██║  ██║██║   ██║████╗  ██║╚══██╔══╝██╔════╝██╔══██╗
██╔██╗ ██║██║   ██║██║   ██║██╔██╗ ██║    ███████║██║   ██║██╔██╗ ██║   ██║   █████╗  ██████╔╝
██║╚██╗██║██║   ██║██║   ██║██║╚██╗██║    ██╔══██║██║   ██║██║╚██╗██║   ██║   ██╔══╝  ██╔══██╗
██║ ╚████║╚██████╔╝╚██████╔╝██║ ╚████║    ██║  ██║╚██████╔╝██║ ╚████║   ██║   ███████╗██║  ██║
╚═╝  ╚═══╝ ╚═════╝  ╚═════╝ ╚═╝  ╚═══╝   ╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═══╝   ╚═╝   ╚══════╝╚═╝  ╚═╝
```

> **Ultimate AI-Powered Product Hunter for noon.com UAE** 🇦🇪

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-green.svg)](https://fastapi.tiangolo.com)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-yellow.svg)](LICENSE)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🔍 **Smart Scraper** | Async httpx + BeautifulSoup4 scraper for noon.com UAE |
| 💰 **Price Tracker** | Track any product's price history over time |
| 🔥 **Deal Detector** | Find flash sales, top discounts & best-value products |
| 📈 **Trend Analyzer** | Trending, bestsellers, new arrivals |
| 🤖 **AI Search** | Natural language search powered by OpenAI GPT |
| 💬 **AI Chat** | Conversational shopping assistant (NoonBot) |
| 🧠 **Price Predictor** | Prophet / linear regression price forecasting |
| ⭐ **Review Analyzer** | NLP sentiment analysis with TextBlob |
| 🔔 **Smart Alerts** | Email + Discord/Slack webhook price-drop notifications |
| 🌐 **REST API** | Full FastAPI with Swagger UI at `/docs` |
| 📊 **Dashboard** | Interactive Streamlit dashboard with Plotly charts |
| 🐳 **Docker Ready** | One-command deploy with docker-compose |

---

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/zainsarfrazzkhan-commits/noonhunter.git
cd noonhunter
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your settings (OpenAI key is optional)
```

### 3. Run the API

```bash
python -m src.api.app
# API available at http://localhost:8000
# Swagger docs at http://localhost:8000/docs
```

### 4. Run the Dashboard

```bash
streamlit run dashboard/streamlit_app.py
# Dashboard at http://localhost:8501
```

### 5. Docker (Recommended)

```bash
docker-compose -f docker/docker-compose.yml up -d
# API: http://localhost:8000
# Dashboard: http://localhost:8501
```

---

## 📁 Project Structure

```
noonhunter/
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── setup.py                     # Package setup
├── .env.example                 # Environment variables template
├── config/
│   └── settings.py              # Central configuration
├── src/
│   ├── scraper/                 # noon.com web scraper
│   ├── tracker/                 # Price history & stock monitor
│   ├── analyzer/                # Deal detector, trends, comparator, NLP reviews
│   ├── ai/                      # OpenAI search, recommendations, predictor, chat
│   ├── alerts/                  # Email + webhook notifications
│   ├── database/                # SQLAlchemy models + migrations
│   ├── api/                     # FastAPI application
│   └── utils/                   # Helpers, rate limiter, cache, logger
├── dashboard/
│   └── streamlit_app.py         # Streamlit dashboard
├── scripts/
│   ├── run_scraper.py           # CLI: scrape products
│   ├── run_tracker.py           # CLI: manage tracked products
│   └── run_alerts.py            # CLI: alert scheduler
├── tests/                       # pytest test suite
└── docker/                      # Dockerfile + docker-compose
```

---

## 🌐 API Endpoints

### Products
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/products/search` | Search noon.com products |
| `GET` | `/api/products/{product_id}` | Get product details |
| `POST` | `/api/products/compare` | Compare products by query |

### Tracking
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/track` | Start tracking a product |
| `GET` | `/api/track` | List tracked products |
| `GET` | `/api/track/{product_id}/history` | Get price history |
| `DELETE` | `/api/track/{product_id}` | Stop tracking |

### Deals
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/deals` | Best deals by discount % |
| `GET` | `/api/deals/flash` | Flash sales |
| `GET` | `/api/deals/hot` | Hot deals (>=30% off) |

### Alerts
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/alerts` | Create price alert |
| `GET` | `/api/alerts` | List alerts |
| `DELETE` | `/api/alerts/{id}` | Delete alert |
| `POST` | `/api/alerts/check` | Trigger alert check |

### AI
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/ai/search` | Natural language search |
| `POST` | `/api/ai/recommend` | Product recommendations |
| `POST` | `/api/ai/predict/{product_id}` | Price prediction |
| `POST` | `/api/ai/chat` | Chat with NoonBot |

### Analytics
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/analytics/trends` | Trending products |
| `GET` | `/api/analytics/bestsellers` | Bestsellers |
| `GET` | `/api/analytics/category/{cat}` | Category analytics |

---

## ⚙️ Configuration

All configuration is via environment variables (see `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | *(optional)* | OpenAI API key for AI features |
| `DATABASE_URL` | `sqlite:///./noonhunter.db` | Database connection string |
| `REDIS_URL` | *(optional)* | Redis for caching |
| `SMTP_HOST/PORT/USERNAME/PASSWORD` | — | Email notification settings |
| `DISCORD_WEBHOOK_URL` | *(optional)* | Discord notifications |
| `SLACK_WEBHOOK_URL` | *(optional)* | Slack notifications |
| `REQUEST_DELAY_SECONDS` | `2.0` | Delay between scrape requests |
| `ALERT_CHECK_INTERVAL_MINUTES` | `30` | How often to check alerts |

> **AI features** work without an OpenAI key — they gracefully fall back to basic functionality.

---

## 🛠️ CLI Tools

```bash
# Search & scrape products
python scripts/run_scraper.py "Samsung TV" --pages 3 --output results.json

# Track a product
python scripts/run_tracker.py add "https://www.noon.com/uae-en/..."
python scripts/run_tracker.py list
python scripts/run_tracker.py check

# Run the alert scheduler (runs continuously)
python scripts/run_alerts.py
```

---

## 🧪 Tests

```bash
pytest tests/ -v
```

---

## 🏗️ Architecture

```
+-----------------------------------------------------+
|                   NoonHunter                        |
|                                                     |
|  +----------+  +----------+  +------------------+  |
|  | Scraper  |  | Tracker  |  |    AI Engine     |  |
|  |(httpx+BS4)|  |(SQLite)  |  |(OpenAI+sklearn)  |  |
|  +----+-----+  +----+-----+  +--------+---------+  |
|       |              |                 |            |
|  +----v--------------v-----------------v----------+ |
|  |              FastAPI REST API                   | |
|  |         + Streamlit Dashboard                   | |
|  +-------------------------------------------------+ |
|                                                     |
|  +----------+  +----------+  +------------------+  |
|  | Analyzer |  |  Alerts  |  |   Database       |  |
|  |(deals+NLP)|  |(email+wh)|  |   (SQLite)       |  |
|  +----------+  +----------+  +------------------+  |
+-----------------------------------------------------+
```

---

## 🤝 Contributing

1. Fork the repo
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Make your changes and add tests
4. Run tests: `pytest tests/ -v`
5. Submit a PR

---

## 📄 License

Apache License 2.0 — see [LICENSE](LICENSE) for details.

---

*Built with love for the UAE market. Prices are in AED.*
