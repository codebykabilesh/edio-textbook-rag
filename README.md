# EDIO Textbook RAG & SymPy Calculator

A grounded Q&A and electronics calculation assistant over two James Fiore textbooks:
- `Fiore_DC_Electrical_Circuit_Analysis.pdf`
- `Fiore_Semiconductor_Devices.pdf`

## Architecture

![EDIO System Architecture](architecture.png)

```mermaid
flowchart TB
    subgraph Offline["Offline Indexing Pipeline"]
        PDFs["2 Textbook PDFs<br/>(DC Circuit Analysis & Semiconductor Devices)"]
        Chunker["chunker.py<br/>TOC-mapped, page-bounded,<br/>content_type tagged → chunks.jsonl"]
        VecIdx["build_index.py<br/>BAAI/bge-small-en-v1.5<br/>→ chroma_db/ (cosine)"]
        BM25Idx["bm25_index.py<br/>Electronics Tokenizer<br/>→ bm25_index.pkl"]
        PDFs --> Chunker
        Chunker --> VecIdx
        Chunker --> BM25Idx
    end

    subgraph Online["Online Query & Verification Pipeline"]
        UI["app.py (Streamlit)<br/>or api.py (FastAPI /ask)"]
        Router{"chat_service.py<br/>is_numerical_question()"}

        subgraph CalcPath["Numerical Path (calculator.py)"]
            Extract["call_llm()<br/>JSON extraction only"]
            SymPy["SymPy Solver + SI Units<br/>+ Independent Crosscheck"]
            SrcGuard["Formula Source Lookup<br/>+ confirm_formula_source()"]
            Extract --> SymPy --> SrcGuard
        end

        subgraph RagPath["Book Chat Path (rag.py)"]
            Ret["hybrid_routed<br/>Vector + BM25 (RRF k=60)<br/>+ Book/Type Boost"]
            Prompt["build_prompt()<br/>Passages labeled [1]..[5]"]
            LLM["call_llm()<br/>NVIDIA Nemotron"]
            CiteGuard["render_id_citations()<br/>Map [N] → (Book, p. X)<br/>Flag invalid/missing IDs"]
            Ret --> Prompt --> LLM --> CiteGuard
        end

        Preview["extractor.py<br/>render_page_png()<br/>Visual PDF Page Preview"]
        UI --> Router
        Router -- "Yes (units / calc)" --> Extract
        Router -- "No (or missing value fallback)" --> Ret
        SrcGuard --> Preview
        CiteGuard --> Preview
    end

    VecIdx -.-> Ret
    BM25Idx -.-> Ret
    VecIdx -.-> SrcGuard
    BM25Idx -.-> SrcGuard
```

## Setup & Run

### 1. Clone & Create a Virtual Environment
```powershell
git clone https://github.com/codebykabilesh/edio-textbook-rag.git
cd edio-textbook-rag
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Add the Textbook PDFs
Place the two James Fiore PDFs in the project root:
- `Fiore_DC_Electrical_Circuit_Analysis.pdf`
- `Fiore_Semiconductor_Devices.pdf`

### 3. Configure Your API Key
Copy `.env.example` to `.env` and set your NVIDIA Nemotron API key:
```powershell
Copy-Item .env.example .env
# Edit .env and set:
# NVIDIA_API_KEY=nvapi-your-key-here
```

### 4. Build Chunks & Search Indexes (One-Time)
```powershell
python chunker.py --max-chars 1500 --output chunks.jsonl
python build_index.py
```
- `build_index.py` embeds all 1,423 chunks with `BAAI/bge-small-en-v1.5` (L2-normalized, cosine space) into `chroma_db/`. Re-running skips embedding automatically if the count matches.
- `bm25_index.pkl` is built automatically on the first BM25/hybrid query and cached on disk.

---

## Running the App & Backend

### Option A: Run the FastAPI Backend (`api.py`)
Start the API server:
```powershell
uvicorn api:app --host 127.0.0.1 --port 8000 --reload
```
- **Interactive Swagger Docs:** `http://127.0.0.1:8000/docs`
- **Health check:**
  ```powershell
  Invoke-RestMethod -Uri "http://127.0.0.1:8000/health"
  ```
- **Query `POST /ask` (PowerShell):**
  ```powershell
  Invoke-RestMethod -Uri "http://127.0.0.1:8000/ask" `
    -Method Post `
    -ContentType "application/json" `
    -Body '{"question": "How does a Zener diode regulate voltage?", "top_k": 5, "exclude_exercises": true, "exclude_summary": true}'
  ```
- **Query `POST /ask` (curl):**
  ```bash
  curl -X POST http://127.0.0.1:8000/ask \
    -H "Content-Type: application/json" \
    -d '{"question": "How does a Zener diode regulate voltage?", "top_k": 5}'
  ```

### Option B: Run the Streamlit Frontend (`app.py`)
```powershell
streamlit run app.py
```
Open `http://localhost:8501` in your browser. The app includes:
- **Ask Textbooks / Calculator:** Smart router (SymPy calculator for numerical problems, hybrid-routed RAG with `[1]–[5]` ID-verified citations for concepts) + one-click PDF page image preview on every source.
- **Sidebar Pipeline Switch:** Compare `hybrid_routed`, `hybrid`, and `vector` live.
- **PDF Page Extractor:** Upload any PDF and extract or preview individual pages.

---

## Evaluation & Tests

### Run Retrieval & End-to-End Benchmarks
```powershell
python eval.py --retriever vector --k 5
python eval.py --retriever bm25 --k 5
python eval.py --retriever hybrid --k 5
python eval.py --retriever hybrid_routed --k 5
python eval_e2e.py --pipeline hybrid_routed
```

| Retriever / Stage | Top-5 Hit Rate | MRR@5 | Notes |
|---|---:|---:|---|
| `bm25` | 6/15 (40.0%) | 0.2333 | Electronics unit/symbol tokenizer |
| `vector` (baseline) | 11/15 (73.3%) | 0.4211 | `bge-small` + cosine similarity |
| `hybrid` (RRF `k=60`) | 11/15 (73.3%) | 0.5189 | 100% on `hard` tier |
| **`hybrid_routed`** | **11/15 (73.3%)** | **0.6000** | +Book/type boost (+42.5% MRR vs. baseline) |

- **End-to-End (`hybrid_routed` + Nemotron + SymPy):** **3/3 (100%)** numerical accuracy · **2/2 (100%)** out-of-scope refusal · **93.3%** citation validity.

### Run Unit Tests (35/35 Passing)
```powershell
python -m unittest discover -s tests -v
```
