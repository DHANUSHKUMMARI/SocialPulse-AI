# 📊 SocialPulse AI

> **AI-powered social media analytics platform** — collect, process, analyse, and forecast engagement metrics across YouTube, Instagram, and TikTok with machine learning, sentiment analysis, and an NLP-driven AI assistant.

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Status: Active Development](https://img.shields.io/badge/status-active%20development-green.svg)]()

---

## 🗺️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         SocialPulse AI                              │
│                                                                     │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────────────┐   │
│  │  Data Layer  │   │  ML / NLP    │   │   Presentation       │   │
│  │              │   │  Pipeline    │   │   Layer              │   │
│  │ ┌──────────┐ │   │              │   │                      │   │
│  │ │ YouTube  │ │   │ ┌──────────┐ │   │ ┌──────────────────┐ │   │
│  │ │    API   │─┼───┼▶│Sentiment │ │   │ │  Streamlit       │ │   │
│  │ └──────────┘ │   │ │Analysis  │ │   │ │  Dashboard       │ │   │
│  │              │   │ └────┬─────┘ │   │ └────────┬─────────┘ │   │
│  │ ┌──────────┐ │   │      │       │   │          │           │   │
│  │ │Instagram │ │   │ ┌────▼─────┐ │   │ ┌────────▼─────────┐ │   │
│  │ │    API   │─┼───┼▶│Engagement│ │   │ │  Plotly Charts   │ │   │
│  │ └──────────┘ │   │ │Predictor │ │   │ └──────────────────┘ │   │
│  │              │   │ └────┬─────┘ │   │                      │   │
│  │ ┌──────────┐ │   │      │       │   │ ┌──────────────────┐ │   │
│  │ │  TikTok  │ │   │ ┌────▼─────┐ │   │ │  AI Assistant    │ │   │
│  │ │    API   │─┼───┼▶│Forecaster│ │   │ │  (OpenAI/LC)     │ │   │
│  │ └──────────┘ │   │ └──────────┘ │   │ └──────────────────┘ │   │
│  │              │   │              │   │                      │   │
│  │ ┌──────────┐ │   └──────────────┘   └──────────────────────┘   │
│  │ │Synthetic │ │                                                  │
│  │ │ Data Gen │ │   ┌────────────────────────────────────────────┐ │
│  │ └──────────┘ │   │            PostgreSQL + SQLAlchemy          │ │
│  └──────────────┘   │     posts | comments | metrics | models    │ │
│                      └────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 📦 Module Overview

| # | Module | Description | Status |
|---|--------|-------------|--------|
| 1 | **Synthetic Data Generator** | Generates 18K posts + 55K comments with realistic distributions | ![Phase 1](https://img.shields.io/badge/Phase%201-Complete-brightgreen) |
| 2 | **Database Layer** | SQLAlchemy ORM models, Alembic migrations, connection pooling | ![Phase 2](https://img.shields.io/badge/Phase%202-Complete-brightgreen) |
| 3 | **Data Collectors** | YouTube, Instagram, TikTok API clients with mock fallback | ![Phase 3](https://img.shields.io/badge/Phase%203-Complete-brightgreen) |
| 4 | **Sentiment Analysis** | VADER + TextBlob + Transformers ensemble, comment NLP | ![Phase 4](https://img.shields.io/badge/Phase%204-Complete-brightgreen) |
| 5 | **Engagement Prediction** | XGBoost / LightGBM models for likes, shares, reach forecasting | ![Phase 5](https://img.shields.io/badge/Phase%205-Complete-brightgreen) |
| 6 | **Trend Forecasting** | Prophet time-series models, anomaly detection, trend alerts | ![Phase 6](https://img.shields.io/badge/Phase%206-Complete-brightgreen) |
| 7 | **ETL Pipeline** | Orchestrated data pipeline with scheduling, retry, and logging | ![Phase 7](https://img.shields.io/badge/Phase%207-Complete-brightgreen) |
| 8 | **Reporting Engine** | Auto-generated PDF/HTML reports with Plotly visualisations | ![Phase 8](https://img.shields.io/badge/Phase%208-Complete-brightgreen) |
| 9 | **Streamlit Dashboard** | Interactive multi-page analytics dashboard | ![Phase 9](https://img.shields.io/badge/Phase%209-Complete-brightgreen) |
| 10 | **AI Assistant** | LangChain + OpenAI NL-to-SQL analytics chatbot | ![Phase 10](https://img.shields.io/badge/Phase%2010-In%20Progress-yellow) |
## Phase 4 – Analytics & AI

The next phase introduces an **analytics package** that exposes a FastAPI HTTP API for advanced insights and model serving. It includes a health check endpoint and a placeholder prediction endpoint, ready to be extended with real ML models.

---

## ⚡ Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 14+ (or use SQLite for development)
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/your-org/socialpulse-ai.git
cd socialpulse-ai
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
cp .env.example .env
# Edit .env with your API keys and database credentials
```

### 5. Set Up the Database

```bash
# Run Alembic migrations
alembic upgrade head
```

### 6. Generate Synthetic Data (Development Mode)

```bash
python -m backend.data_generation.synthetic_generator
```

### 7. Launch the Dashboard

```bash
streamlit run streamlit_app/app.py
```

---

## 📁 Project Structure

```
socialpulse-ai/
│
├── 📄 requirements.txt          # Pinned Python dependencies
├── 📄 .env.example              # Environment variable template
├── 📄 .gitignore                # Git ignore rules
├── 📄 README.md                 # This file
│
├── 📂 backend/                  # Core Python application
│   ├── config.py                # Centralised settings (loads .env)
│   ├── 📂 database/             # SQLAlchemy models & Alembic migrations
│   │   ├── models.py            # ORM table definitions
│   │   ├── connection.py        # Engine / session factory
│   │   └── migrations/          # Alembic version scripts
│   ├── 📂 collectors/           # API data collection clients
│   │   ├── youtube_collector.py
│   │   ├── instagram_collector.py
│   │   └── tiktok_collector.py
│   ├── 📂 processors/           # NLP & ML processing modules
│   │   ├── sentiment_analyzer.py
│   │   ├── engagement_predictor.py
│   │   └── trend_forecaster.py
│   ├── 📂 pipeline/             # ETL orchestration
│   │   ├── orchestrator.py
│   │   └── scheduler.py
│   └── 📂 data_generation/      # Synthetic data factory
│       └── synthetic_generator.py
│
├── 📂 streamlit_app/            # Streamlit dashboard pages
│   ├── app.py                   # Entry point
│   └── pages/                   # Multi-page layout
│
├── 📂 data/                     # Data storage (git-ignored contents)
│   ├── raw/                     # Raw API responses
│   ├── processed/               # Cleaned Parquet files
│   ├── uploads/                 # User-uploaded CSVs
│   └── synthetic/               # Generated synthetic datasets
│
├── 📂 models/                   # Saved ML model artifacts (.pkl, .h5)
├── 📂 reports/                  # Generated PDF/HTML reports
├── 📂 notebooks/                # Jupyter exploration notebooks
├── 📂 docs/                     # Extended documentation
├── 📂 database/                 # Alembic root config
└── 📂 tests/                    # pytest test suite
    ├── test_collectors.py
    ├── test_processors.py
    └── test_pipeline.py
```

---

## 🛠️ Tech Stack

| Category | Technology | Version | Purpose |
|----------|-----------|---------|---------|
| **Language** | Python | 3.11+ | Core runtime |
| **Database** | PostgreSQL | 14+ | Primary data store |
| **ORM** | SQLAlchemy | 2.0.25 | Database abstraction layer |
| **Migrations** | Alembic | 1.13.1 | Schema version control |
| **Dashboard** | Streamlit | 1.29.0 | Interactive web UI |
| **Visualisation** | Plotly | 5.18.0 | Interactive charts |
| **ML - Ensemble** | XGBoost / LightGBM | 2.0.3 / 4.2.1 | Engagement prediction |
| **Time Series** | Prophet | 1.1.5 | Trend forecasting |
| **NLP - Classic** | VADER / TextBlob | 3.3.2 / 0.18.0 | Sentiment analysis |
| **NLP - Deep** | Transformers | 4.37.0 | BERT-based sentiment |
| **AI Assistant** | LangChain + OpenAI | 0.1.1 / 1.10.0 | NL-to-SQL chatbot |
| **Data Processing** | Pandas / NumPy | 2.1.4 / 1.26.3 | Data wrangling |
| **Synthetic Data** | Faker | 22.0.0 | Realistic test data |
| **Testing** | pytest | 7.4.4 | Unit & integration tests |
| **Logging** | loguru / rich | 0.7.2 / 13.7.0 | Structured logging & output |

---

## 🔑 API Keys Required

| Service | Environment Variable | Required For |
|---------|---------------------|--------------|
| YouTube Data API v3 | `YOUTUBE_API_KEY` | Live YouTube data collection |
| Instagram Graph API | `INSTAGRAM_ACCESS_TOKEN` | Live Instagram data collection |
| TikTok API | `TIKTOK_ACCESS_TOKEN` | Live TikTok data collection |
| OpenAI | `OPENAI_API_KEY` | Phase 10 AI Assistant |

> **Note:** All collectors fall back to **mock/synthetic mode** when API keys are not present. The full pipeline runs end-to-end without any keys during development.

---

## 🧪 Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ --cov=backend --cov-report=html

# Run a specific test module
pytest tests/test_processors.py -v
```

---

## 📊 Data Flow

```
API / Synthetic Generator
        │
        ▼
  Raw JSON / CSV
        │
        ▼
  ETL Pipeline (backend/pipeline/)
        │
        ├──▶ Sentiment Analysis ──▶ sentiment_scores table
        │
        ├──▶ Engagement Predictor ──▶ predictions table
        │
        └──▶ Trend Forecaster ──▶ forecasts table
                                        │
                                        ▼
                              PostgreSQL Database
                                        │
                                        ▼
                            Streamlit Dashboard / Reports
                                        │
                                        ▼
                              AI Assistant (Phase 10)
```

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Follow PEP-8 and add type hints to all functions
4. Write tests for new functionality in `tests/`
5. Ensure all tests pass: `pytest tests/ -v`
6. Submit a pull request with a clear description of changes

### Code Standards

- **Style**: PEP-8, enforced by `black` and `flake8`
- **Type hints**: Required on all function signatures
- **Docstrings**: Google-style, required on all public classes and functions
- **Logging**: Use `logging.getLogger(__name__)`, no `print()` statements
- **Error handling**: Specific exception types, never bare `except:`

---

## 📄 License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.

---

## 📬 Contact

**SocialPulse AI Team**
- Project maintained as part of the Social Engagement Initiative
- Issues and PRs welcome via GitHub

---

*Built with ❤️ for data-driven social media strategy*
