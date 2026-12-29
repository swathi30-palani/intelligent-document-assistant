# 🤖 Intelligent Document Assistant

An AI-powered document assistant that allows users to upload documents, search their content, and get context-aware answers using a Hybrid Retrieval-Augmented Generation (RAG) pipeline.

Built using Python, Streamlit, Google Gemini, Qdrant, and Hugging Face models.

## 🚀 Project Overview

The Intelligent Document Assistant simplifies document understanding by combining semantic search, keyword-based retrieval, and reranking to retrieve relevant information from uploaded documents.

Instead of manually searching through lengthy documents, users can interact with an AI assistant and receive answers based on their document content.

## ✨ Key Features

- **Document Upload:** Upload and process PDF documents.
- **Hybrid RAG:** Combines dense vector retrieval and sparse keyword-based retrieval.
- **Semantic Search:** Understands the meaning and context of user queries.
- **Reranking:** Reorders retrieved results to improve relevance.
- **AI-Powered Answers:** Generates context-aware responses using Google Gemini.
- **User Authentication:** Provides login and session management.
- **Chat History:** Maintains previous conversations.
- **Document Management:** View and manage uploaded documents.
- **Dashboard:** Access document and application information.
- **Local Vector Storage:** Uses Qdrant for storing and retrieving document embeddings.

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| LLM | Google Gemini |
| Vector Database | Qdrant |
| Embeddings | Sentence Transformers |
| Sparse Retrieval | BM25 |
| Reranking | Cross-Encoder |
| Database | SQLite |
| Testing | Pytest |
| Development Tool | VS Code |

## 🏗️ Project Architecture

```text
                User
                 |
                 v
          Streamlit Interface
                 |
                 v
          Document Upload
                 |
                 v
          PDF Processing
                 |
                 v
          Text Chunking
                 |
                 v
         Embedding Generation
                 |
                 v
          Qdrant Vector DB
                 |
                 v
            User Query
                 |
                 v
          Hybrid Retrieval
                 |
                 v
             Reranking
                 |
                 v
        Relevant Document Context
                 |
                 v
          Google Gemini LLM
                 |
                 v
          AI-Generated Answer
```

## 📂 Project Structure

```text
intelligent-document-assistant/
│
├── config/
│   ├── database_config.py
│   ├── gemini_config.py
│   ├── huggingface_config.py
│   ├── qdrant_config.py
│   └── settings.py
│
├── data/
│   ├── db/
│   ├── processed/
│   └── uploads/
│
├── scripts/
│   └── check_setup.py
│
├── src/
│   ├── auth/
│   ├── database/
│   ├── generation/
│   ├── ingestion/
│   ├── reranking/
│   ├── retrieval/
│   ├── utils/
│   └── vectorstore/
│
├── tests/
│
├── views/
│   ├── ai_assistant.py
│   ├── auth_page.py
│   ├── chat_history.py
│   ├── hybrid_search.py
│   ├── my_documents.py
│   ├── profile.py
│   └── settings.py
│
├── .env.example
├── .gitignore
├── app.py
├── requirements.txt
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/swathi30-palani/intelligent-document-assistant.git
```

### 2. Navigate to Project Directory

```bash
cd intelligent-document-assistant
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate Virtual Environment

Windows:

```bash
.venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Environment Variables

Create your local `.env` file using the example configuration.

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Add your Google Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Keep your actual `.env` file private. Never upload API keys to GitHub.

### 7. Run the Application

```bash
streamlit run app.py
```

The application will open in your browser.

## 🧪 Testing

Run the test suite using:

```bash
pytest -v
```

## 🔐 Security

- Environment variables are stored locally.
- API keys are excluded from version control.
- Local databases and uploaded documents are excluded from Git tracking.
- Authentication and session management are implemented.

## 🎯 Project Objectives

- Explore practical applications of Retrieval-Augmented Generation.
- Implement hybrid document retrieval.
- Improve retrieval relevance through reranking.
- Integrate Large Language Models into a document assistant.
- Build an interactive AI-powered application.

## 👩‍💻 Developer

**Swathi Palani**

B.Tech – Artificial Intelligence and Data Science

GitHub: [swathi30-palani](https://github.com/swathi30-palani)

Project Repository: [Intelligent Document Assistant](https://github.com/swathi30-palani/intelligent-document-assistant)

---

⭐ If you find this project interesting, feel free to explore the repository!
