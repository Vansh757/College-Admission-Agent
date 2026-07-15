# 🎓 College Admission Agent
### AI-Powered Admission Counselor — IBM watsonx.ai × Granite × LangChain × RAG

> **IBM SkillsBuild / AICTE Internship Project**
> Built with IBM Granite LLM via watsonx.ai, LangChain, ChromaDB, and Flask.

---

## 📋 Table of Contents
- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Agent Instructions](#agent-instructions)
- [Uploading Documents](#uploading-documents)
- [Deployment](#deployment)
- [Tech Stack](#tech-stack)

---

## 🌟 Overview

The **College Admission Agent** is a full-stack AI application that acts as an intelligent, 24/7 admission counselor for students and parents. It uses **Retrieval-Augmented Generation (RAG)** to answer admission-related questions by retrieving information from uploaded institutional documents (brochures, fee structures, policies, FAQs) and generating grounded, cited answers using **IBM Granite LLM** via **watsonx.ai**.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🤖 **ARIA AI Chat** | Conversational AI counselor powered by IBM Granite |
| 📄 **RAG Pipeline** | LangChain + ChromaDB semantic retrieval from PDFs/docs |
| 📊 **Dashboard** | Admission stats, progress tracker, course listing |
| ✅ **Eligibility Checker** | Instant eligibility verification with category support |
| 💰 **Fee Structure** | Detailed fee breakdown retrieved from documents |
| 🏆 **Scholarships** | Merit, need-based, category, and sports scholarships |
| 📅 **Important Dates** | Admission calendar and deadline reminders |
| 📂 **Document Upload** | Upload & index PDFs/TXT/DOCX via drag-and-drop |
| 🌐 **Multi-Language** | English and Hindi support |
| 📖 **Source Citations** | Answers cite the exact source document and page |
| 🌙 **Dark/Light Mode** | Toggle between themes |
| 📱 **Responsive UI** | Mobile-first Bootstrap 5 design |

---

## 🏗 Architecture

```
User Query
    │
    ▼
Flask Backend (app.py)
    │
    ├── LangChain ConversationalRetrievalChain
    │       │
    │       ├── ChromaDB Retriever
    │       │       └── HuggingFace Embeddings (all-MiniLM-L6-v2)
    │       │               └── Uploaded Documents (PDF/TXT/DOCX)
    │       │
    │       └── IBM Granite LLM (ibm/granite-13b-chat-v2)
    │               └── watsonx.ai API
    │
    └── Answer + Source Citations → Frontend
```

---

## 📁 Project Structure

```
College Admission Agent/
│
├── app/
│   ├── app.py                  ← Flask entry point & all routes
│   ├── config/
│   │   ├── __init__.py
│   │   └── config.py           ← All configuration & constants
│   ├── utils/
│   │   ├── __init__.py
│   │   └── rag_pipeline.py     ← RAG pipeline (LangChain + ChromaDB + Granite)
│   │                             ⭐ Contains AGENT INSTRUCTIONS section
│   ├── templates/
│   │   ├── base.html           ← Navbar, footer, theme toggle
│   │   ├── index.html          ← Landing / home page
│   │   ├── dashboard.html      ← Student admission dashboard
│   │   └── chat.html           ← ARIA chat interface
│   ├── static/
│   │   ├── css/styles.css      ← Full custom stylesheet
│   │   └── js/
│   │       ├── main.js         ← Shared: theme, status, upload utils
│   │       ├── chat.js         ← Chat interface logic
│   │       └── dashboard.js    ← Dashboard & eligibility checker
│   ├── data/                   ← Sample admission documents (auto-indexed)
│   │   ├── admission_brochure.txt
│   │   ├── fee_structure.txt
│   │   ├── scholarships.txt
│   │   └── faq.txt
│   ├── vectorstore/            ← ChromaDB persisted vectors (auto-created)
│   └── uploads/                ← User-uploaded documents (auto-created)
│
├── .env.example                ← Environment variable template
├── requirements.txt            ← Python dependencies
└── README.md                   ← This file
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- IBM Cloud account with watsonx.ai access
- IBM Cloud API Key
- watsonx.ai Project ID

### 1. Clone / Download the Project

```bash
cd "College Admission Agent"
```

### 2. Create a Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

> ⏳ First run downloads the embedding model (~90MB). This is a one-time download.

### 4. Configure Environment Variables

```bash
# Copy the example file
copy .env.example .env        # Windows
cp .env.example .env          # macOS/Linux
```

Edit `.env` and fill in your credentials:

```env
IBM_API_KEY=your_actual_ibm_api_key
WATSONX_PROJECT_ID=your_actual_project_id
WATSONX_URL=https://us-south.ml.cloud.ibm.com
FLASK_SECRET_KEY=your-random-secret-string
```

### 5. Run the Application

```bash
cd app
python app.py
```

Open your browser at: **http://localhost:5000**

---

## ⚙️ Configuration

All configuration is in `app/config/config.py` and read from `.env`:

| Variable | Description | Default |
|---|---|---|
| `IBM_API_KEY` | IBM Cloud API Key | *required* |
| `WATSONX_PROJECT_ID` | watsonx.ai Project ID | *required* |
| `WATSONX_URL` | watsonx.ai region URL | `us-south.ml.cloud.ibm.com` |
| `FLASK_SECRET_KEY` | Flask session secret | *change in prod* |
| `EMBEDDING_MODEL` | HuggingFace model | `all-MiniLM-L6-v2` |
| `CHUNK_SIZE` | Document chunk size | `1000` |
| `CHUNK_OVERLAP` | Chunk overlap | `200` |
| `RETRIEVAL_TOP_K` | Retrieved chunks per query | `5` |
| `MAX_UPLOAD_SIZE_MB` | Max upload file size | `50` |

### Changing the Granite Model

In `app/config/config.py`, update:
```python
GRANITE_MODEL_ID = "ibm/granite-13b-chat-v2"
# Other options:
# "ibm/granite-3-8b-instruct"
# "ibm/granite-13b-instruct-v2"
```

---

## 🧠 Agent Instructions

The agent's behavior, persona, and policies are fully customizable in **one place**:

```
app/utils/rag_pipeline.py  →  AGENT_INSTRUCTIONS variable
```

You can customize:
- **Persona & Tone** — Name, communication style, empathy level
- **Supported Languages** — Add/remove languages
- **Response Format** — Bullet points, tables, numbered steps
- **Admission Policies** — Reservation rules, fee policies, deadlines
- **Safety Rules** — What topics to avoid or redirect
- **Institution Details** — University name, contact, hours
- **Citation Format** — How sources are cited

No application logic changes needed — only edit `AGENT_INSTRUCTIONS`.

---

## 📄 Uploading Documents

ARIA answers questions based on uploaded institutional documents.

### Supported Formats
- **PDF** — Admission brochures, fee structure PDFs, notifications
- **TXT** — Plain text documents, FAQs, regulations
- **DOCX** — Word documents

### How to Upload
1. **Via Dashboard** — Drag & drop or click "Choose Files" in the Upload section
2. **Via Chat** — Use the "Upload Document" button in the sidebar
3. **Auto-index** — Place files in `app/data/` and restart the server

### Sample Documents Included
The `app/data/` directory contains 4 sample documents:
- `admission_brochure.txt` — Programs, eligibility, dates, process
- `fee_structure.txt` — Complete fee breakdown
- `scholarships.txt` — All scholarship schemes
- `faq.txt` — 23 frequently asked questions

---

## 🌐 Deployment

### Production with Gunicorn (Linux/macOS)

```bash
pip install gunicorn
cd app
gunicorn -w 2 -b 0.0.0.0:5000 app:app
```

### Docker Deployment

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ .
ENV FLASK_ENV=production
EXPOSE 5000
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "app:app"]
```

```bash
docker build -t college-admission-agent .
docker run -p 5000:5000 \
  -e IBM_API_KEY=your_key \
  -e WATSONX_PROJECT_ID=your_id \
  college-admission-agent
```

### Environment Variables for Production

```bash
export FLASK_ENV=production
export FLASK_DEBUG=False
export FLASK_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
```

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| **LLM** | IBM Granite (`ibm/granite-13b-chat-v2`) |
| **LLM Platform** | IBM watsonx.ai |
| **RAG Framework** | LangChain |
| **Vector Database** | ChromaDB |
| **Embeddings** | HuggingFace `all-MiniLM-L6-v2` |
| **PDF Processing** | PyPDF |
| **Web Framework** | Flask 3.0 |
| **Frontend** | Bootstrap 5 + Custom CSS |
| **Icons** | Bootstrap Icons |
| **Markdown Rendering** | marked.js |

---

## 🔑 Getting IBM API Credentials

1. Sign up at [IBM Cloud](https://cloud.ibm.com)
2. Go to **Manage → Access (IAM) → API Keys** → Create API Key
3. Open [watsonx.ai](https://dataplatform.cloud.ibm.com/)
4. Create a project → Copy the **Project ID** from project settings
5. Paste both into your `.env` file

---

## 📸 Screenshots

| Page | Description |
|---|---|
| `/` | Hero landing page with features and program preview |
| `/dashboard` | Full admission dashboard with stats, courses, tracker |
| `/chat` | ARIA chat interface with sidebar and document upload |

---

## 🤝 Contributing / Customization

1. **Add new courses** — Update `app/data/admission_brochure.txt` or upload new PDFs
2. **Change institution** — Edit `INSTITUTION` dict in `app/config/config.py`
3. **Modify AI behavior** — Edit `AGENT_INSTRUCTIONS` in `app/utils/rag_pipeline.py`
4. **Add a new page** — Create template in `app/templates/`, add route in `app/app.py`

---

## 📝 License

MIT License — Free to use, modify, and distribute.

---

*Built for IBM SkillsBuild × AICTE Internship · Powered by IBM Granite & watsonx.ai*
