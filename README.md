# EDIO Textbook RAG & SymPy Calculator

A grounded Q&A and electronics calculation assistant over two James Fiore textbooks:
- `Fiore_DC_Electrical_Circuit_Analysis.pdf`
- `Fiore_Semiconductor_Devices.pdf`

## Tech Stack & Databases

| Component | Technology / Store | Role |
|---|---|---|
| **PDF Parsing & Preview** | PyMuPDF (`pymupdf`) | TOC-mapped, page-bounded chunking + live PNG page previews |
| **Embeddings** | `BAAI/bge-small-en-v1.5` | L2-normalized dense embeddings (cosine similarity) |
| **Vector Database** | **ChromaDB** (`chroma_db/`) | Persistent vector store (`edio_textbooks` collection, 1,423 vectors) |
| **Lexical Index** | **BM25Okapi** (`bm25_index.pkl`) | Persisted keyword index with electronics unit/symbol tokenizer |
| **LLM** | NVIDIA Nemotron (`nvidia/nemotron-3.5-lightning-30b-a3b`) | Grounded `[1]–[5]` ID-cited answers & JSON formula extraction |
| **Symbolic Math** | SymPy | Exact formula solving, SI unit conversion, and cross-checking |
| **Backend & UI** | FastAPI (`api.py`) + Streamlit (`app.py`) | REST `/ask` endpoint and interactive web UI |

> **Note:** The raw textbook PDFs (`*.pdf`) and generated database artifacts (`chroma_db/`, `bm25_index.pkl`) are excluded via `.gitignore` and rebuilt locally in Step 4 below.

## Architecture

![EDIO System Architecture](architecture.png)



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

### Run the FastAPI Backend (`api.py`)
Start the API server:
```powershell
uvicorn api:app --host 127.0.0.1 --port 8000 --reload
```

### Run the Streamlit Frontend (`app.py`)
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

### Retrieval Results (15 Frozen Questions, `k=5`)

| Retriever / Stage | Top-5 Hit Rate | MRR@5 | `easy` | `medium` | `hard` | `numerical` | Notes |
|---|---:|---:|---:|---:|---:|---:|---|
| `bm25` (lexical only) | 6/15 (40.0%) | 0.2333 | 75.0% | 25.0% | 50.0% | 0.0% | Electronics unit/symbol tokenizer |
| `hybrid_rerank` (`bge-reranker-base`) | 10/15 (66.7%) | 0.3533 | 100.0% | 50.0% | 75.0% | 33.3% | +5.82s/query on CPU; `RERANK=False` by default |
| `vector` (**baseline**, `bge-small`) | 11/15 (73.3%) | 0.4211 | 100.0% | **75.0%** | 75.0% | 33.3% | Cosine similarity + BGE query prefix |
| `hybrid` (Vector + BM25, RRF `k=60`) | 11/15 (73.3%) | 0.5189 | 100.0% | 50.0% | **100.0%** | 33.3% | Rescued `h_FE` / `β` on p. 94 |
| **`hybrid_routed`** (**top retriever**) | **11/15 (73.3%)** | **0.6000** | **100.0%** | 50.0% | **100.0%** | 33.3% | +Book/type boost (+42.5% MRR vs. baseline) |

### End-to-End Evaluation (`hybrid_routed` + Nemotron + SymPy)

| Metric | Score | Details |
|---|---:|---|
| **Numerical Accuracy** | **3/3 (100.0%)** | `3.75 mA`, `5 V`, `47 ms` via SymPy + crosscheck + verified PDF pages (`p. 83`, `p. 275`) |
| **Out-of-Scope Refusal** | **2/2 (100.0%)** | Clean refusal with 0 citations (`out_of_scope.json`) |
| **Citation Validity** | **14/15 (93.3%)** | 14 valid; 1 answer (`med_semi_jfet_mosfet`) flagged by guard for omitting `[N]` |

### Run Unit Tests (35/35 Passing)
```powershell
python -m unittest discover -s tests -v
```




## Detailed Architecture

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
