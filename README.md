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

1. **Place the PDFs** in the project root (`d:\EDIO\`):
   - `Fiore_DC_Electrical_Circuit_Analysis.pdf`
   - `Fiore_Semiconductor_Devices.pdf`

2. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Set your NVIDIA API key:**
   Copy `.env.example` to `.env` and add your key (or set `$env:NVIDIA_API_KEY`):
   ```powershell
   Copy-Item .env.example .env
   ```

4. **Build the chunks and vector index:**
   ```powershell
   python chunker.py --max-chars 1500 --output chunks.jsonl
   python build_index.py
   ```
   *(The BM25 index `bm25_index.pkl` is built automatically on first query and cached.)*

5. **Run the Streamlit app:**
   ```powershell
   streamlit run app.py
   ```
