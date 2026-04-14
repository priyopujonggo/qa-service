# Fullstack QA Service (Python + React)

A pure Python Document Question Answering service built without relying on external AI APIs (e.g., OpenAI). This project implements an academic approach to Information Retrieval utilizing a **custom term frequency (BM25) ranking algorithm** and **Extractive Question Answering** techniques.

## Features
- **Data Ingestion**: Upload text `.txt` and structured/nested `.json` files. Content is automatically parsed, cleaned, and chunked.
- **Search & Retrieval**: Implements Okapi BM25 ranking algorithm from scratch with dynamic lexical overlap scoring to overcome long-document biases.
- **Answer Generation**: Generates direct, readable answers via greedy extractive summarization using Jaccard Similarity on segmented sentences. Returns exact context-aware responses with proper Source References (document filename, chunk index, and retrieval score).
- **Frontend App**: Interactive React-based dashboard displaying uploaded statistics, live query generation, and cached state highlights.

---

## Setup Instructions

### Prerequisites
- Python 3.14 (or >= 3.11)
- Node.js >= 18
- NPM / Yarn

### 1. Starting the Backend (FastAPI)
The backend is located in the `backend/` directory. It uses FastAPI for the internal engine.

```bash
cd backend

# Create and activate a virtual environment
python -m venv venv

# Windows
.\venv\Scripts\activate
# Mac / Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the uvicorn server
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
*The API will be available at [http://localhost:8000](http://localhost:8000). Swagger UI Documentation available at `/docs`.*

### 2. Starting the Frontend (React Vite / CRA)
The frontend is located in the `frontend/` directory.

```bash
cd frontend

# Install dependencies
npm install

# Start the development server
npm start
```
*The Web App will automatically open at [http://localhost:3000](http://localhost:3000).*

---

## Architecture Explanation

The repository is structured as a mono-repo separating `frontend/` and `backend/`.

### Backend Components
1. **API Layer (`app/api/`)**: Built using FastAPI for swift concurrency. Separated into `documents.py` (ingestion, persistence) and `qa.py` (retrieval logic).
2. **Text Processing (`app/services/processing.py`)**: Responsible for sanitizing raw input, removing stowords, and generating overlapping text chunks. Includes a lightweight suffix-stripping English stemmer. 
3. **Storage (`app/core/storage.py`)**: Uses a Thread-safe in-memory caching system backed by dynamic JSON serialization (`data/store.json`). Offers extreme simplicity and zero database setup.
4. **Retrieval Engine (`app/services/retrieval.py`)**: 
   - Uses the **Okapi BM25 algorithm**, which is statistically superior to vanilla TF-IDF as it normalizes biases found in long documents. 
   - Uses a custom Keyword Boost mechanism to reward n-gram phrase matches.
5. **Answer Generator (`app/services/answer_generator.py`)**: Simulates AI behavior by stripping fetched chunks into sentences, scoring them against the query tokens, and sorting them recursively to form coherent answers.

### Frontend Components
- **React App**: Employs minimalistic internal state management (`useState`, `useCallback`, `useEffect`).
- **Axios**: Configured to seamlessly proxy requests to the backend (`localhost:8000/api`).
- **CSS Variables**: Utilizing vanilla CSS with dynamic hex scaling (Dark mode glassmorphism and robust layouts).

---

## Design Trade-Offs

1. **In-Memory Storage over Databases**
   - *Advantage:* Absolute minimum friction to start. Perfect for a technical-test timeframe.
   - *Trade-off:* Does not scale horizontally. In a production environment, we should migrate the chunk indices and metadata into a vector/NoSQL database like PostgreSQL or Elasticsearch.
2. **BM25 algorithm vs Embedded Semantic Search (LLMs)**
   - *Advantage:* Satisfies test requirements ("No External AI APIs"). Highly performant and perfectly deterministic. 100% data privacy.
   - *Trade-off:* Incapable of deep semantic understanding or resolving synonyms (e.g., retrieving "canine" when searching for "dog").
3. **Extractive QA vs Generative QA**
   - *Advantage:* Faster and eliminates the risk of "hallucinations". Users inherently trust exact extracted sentences more in high-stakes environments.
   - *Trade-off:* The constructed sentence flow might seem slightly robotic and unnatural lacking conversational bridging words, unlike generative transformers (GPT).
4. **No heavy NLP libraries (like NLTK / spaCy)**
   - *Advantage:* Minimal dependency foot-print. Extremely fast boot up times and very lightweight container footprints (minimal RAM).
   - *Trade-off:* Sentence boundaries, regex cleaning, and stopword management are hardcoded or limited to standard English patterns. Mismatches will occur for complex punctuations.
