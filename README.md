# floorplan-ai-quoter

**AI-powered floorplan-to-quotation engine** — transforms architectural floorplans into detailed furniture quotations using computer vision, semantic search, and LLM-based design analysis.

## Overview

Traditional quotation workflows in interior design and architecture are manual, error-prone, and time-consuming. A designer reviews a floorplan, identifies every piece of furniture, looks up prices across catalogues, and assembles a quotation by hand.

QuotationMaker automates this pipeline end-to-end: upload a floorplan (image or DWG), and the system detects furniture items via object detection, extracts design intent from concept PDFs using LLMs, searches a product catalogue with semantic similarity, and generates a structured quotation — all in one shot.

## Screenshots

| Home | Floorplan Analysis | Quotation |
|---|---|---|
| ![Home](screenshots/home.png) | ![Floorplan Analysis](screenshots/floorplan-analysis.png) | ![Quotation](screenshots/quotation.png) |

## Technical Architecture

```
┌──────────────┐    ┌──────────────────┐    ┌─────────────────┐
│  Floorplan   │───▶│  Roboflow Vision │───▶│  Object Detection│
│  (JPG/DWG)   │    │  (YOLOv8)        │    │  + Counting      │
└──────────────┘    └──────────────────┘    └────────┬────────┘
                                                     │
┌──────────────┐    ┌──────────────────┐             │
│  Concept PDF │───▶│  OpenAI GPT      │             │
│  (stile/design)   │  Summarization   │             │
└──────────────┘    └──────────────────┘             │
                                                     ▼
┌──────────────┐    ┌──────────────────┐    ┌─────────────────┐
│  Product     │───▶│  FAISS Vector    │───▶│  Semantic       │
│  Catalogue   │    │  Search (1536-d) │    │  Product Match  │
│  (SQLite)    │    │  OpenAI Embed    │    │  + Pricing      │
└──────────────┘    └──────────────────┘    └────────┬────────┘
                                                     │
                                                     ▼
                                            ┌─────────────────┐
                                            │  Quotation       │
                                            │  Generator       │
                                            │  (Itemised +     │
                                            │   Total)         │
                                            └─────────────────┘
```

### Key Components

| Layer | Technology | Role |
|---|---|---|
| **Web Framework** | Django 5.1 | Full-stack web app (ORM, routing, templates, admin) |
| **Computer Vision** | Roboflow (YOLOv8) | Floorplan object detection: chairs, tables, sofas, beds — classified and counted per room |
| **LLM Orchestration** | OpenAI GPT-3.5 + text-embedding-ada-002 | Concept PDF summarisation (style, finishes, lighting) + 1536-dim semantic embeddings |
| **Vector Search** | FAISS (IndexFlatL2) | Real-time k-NN product similarity search against catalogue embeddings |
| **CAD Pipeline** | ezdxf | DWG/DXF block extraction and furniture categorisation |
| **Data Ingestion** | openpyxl | XLSX pricelist import with embedded image extraction |
| **UI Rendering** | Django Templates + Markdown2 | Server-rendered HTML with base64-embedded images |

## Features

- **Multi-format upload**: JPG floorplans and DWG/DXF CAD files
- **Automated furniture detection**: YOLO-based object detection groups predictions by class with per-room counts
- **Design intent extraction**: Upload a concept PDF — GPT extracts style, colour palette, finishes, and lighting requirements
- **Semantic product matching**: Natural language queries find the closest matching products via FAISS + OpenAI embeddings
- **Catalogue management**: Admin interface with bulk import from Excel spreadsheets (including product images)
- **Quotation generation**: Itemised quotation with total price, linking detected furniture to catalogue products

## Quick Start

### Prerequisites

- Python 3.11+
- [Roboflow API key](https://roboflow.com/) (free tier)
- [OpenAI API key](https://platform.openai.com/) (for GPT + embeddings)

### Setup

```bash
git clone https://github.com/yourusername/QuotationMaker.git
cd QuotationMaker

python -m venv venv
source venv/bin/activate   # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt

cd webapp/QuotationMaker

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Initialise database and load sample catalogue
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### Importing a Product Catalogue

```bash
cd resources
python numbers2sqlite.py   # imports pricelist.xlsx -> SQLite
```

Building the FAISS index for semantic search:

```bash
python sqlite2faiss.py     # generates faiss_index.bin + product_ids.npy
```

> **Note**: The FAISS index must be placed at `dwg2quotation/ml_models/` for the web app to find it.

## Project Structure

```
QuotationMaker/
├── screenshots/                     # App screenshots
├── webapp/
│   └── QuotationMaker/
│       ├── QuotationMaker/          # Django project config
│       │   ├── settings.py
│       │   ├── urls.py
│       │   └── wsgi.py / asgi.py
│       └── dwg2quotation/           # Main Django app
│           ├── models.py            # Project + Product ORM models
│           ├── views.py             # CV pipeline, LLM calls, search
│           ├── urls.py              # Route definitions
│           ├── templates/           # HTML templates (Django)
│           ├── static/              # CSS/JS assets
│           └── ml_models/           # FAISS index + product IDs
├── resources/
│   ├── numbers2sqlite.py            # Excel -> SQLite importer
│   ├── sqlite2faiss.py              # Embedding generator + FAISS builder
│   ├── blockExtractor.py            # DXF block parser for CAD files
│   └── analizza_mobili.py           # Furniture analysis aggregator
├── README.md
├── LICENSE
├── requirements.txt
├── .env.example
└── .gitignore
```

## Why This Matters (Technical Depth)

- **Multi-modal AI pipeline**: Combines computer vision (object detection), NLP (LLM summarisation), and vector search (embeddings) in a single application
- **Production-adjacent stack**: Django ORM for persistence, FAISS for approximate nearest-neighbour search at scale, OpenAI for both chat completions and text embeddings
- **Real-world CAD integration**: Parsing DWG/DXF files — a non-trivial engineering challenge involving block extraction, coordinate transforms, and entity classification
- **End-to-end automation**: From raw floorplan PDF/image to structured commercial quotation — eliminates hours of manual work per project

## License

MIT
