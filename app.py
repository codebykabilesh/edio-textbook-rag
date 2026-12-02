"""Streamlit app wiring hybrid/vector retrieval, cited-ID book chat, and SymPy calculator."""

from pathlib import Path

import streamlit as st

from bm25_index import load_or_build_bm25
from chat_service import RERANK, route_and_answer
from extractor import extract_page_text, get_pdf_info, render_page_png
from quiz import generate_quiz
from retrieve import _get_collection, _get_model

st.set_page_config(
    page_title="EDIO Textbook Assistant",
    page_icon="📘",
    layout="wide",
)


@st.cache_resource
def init_resources() -> dict[str, object]:
    """Cache the embedding model, Chroma collection, and BM25 index across queries."""
    model = _get_model()
    collection = _get_collection()
    bm25 = load_or_build_bm25()
    return {"model": model, "collection": collection, "bm25": bm25}


st.title("📘 EDIO Textbook Assistant")

with st.sidebar:
    st.header("Retrieval Settings")
    pipeline = st.radio(
        "Pipeline",
        options=["hybrid_routed", "hybrid", "vector"],
        index=0,
        help="Compare routed hybrid, standard hybrid (RRF), and vector-only retrieval.",
    )
    st.caption(f"Reranker enabled: `{RERANK}`")

try:
    init_resources()
except Exception as exc:
    st.error(f"Could not load textbook indexes: {exc}")
    st.stop()

tab_chat, tab_quiz, tab_pdf = st.tabs(
    ["💬 Ask Textbooks / Calculator", "📝 Quiz Generator", "📄 PDF Page Extractor"]
)

with tab_chat:
    with st.form("question_form"):
        question = st.text_input(
            "Ask a question",
            placeholder="e.g., What is Ohm's law? or Calculate the RC time constant when R = 4.7 kOhm and C = 10 uF.",
        )
        submitted = st.form_submit_button("Ask", type="primary")

    if submitted:
        if not question.strip():
            st.warning("Please enter a question.")
        else:
            with st.spinner("Thinking..."):
                try:
                    st.session_state["last_result"] = route_and_answer(
                        question=question.strip(),
                        pipeline=pipeline,
                        rerank=RERANK,
                        top_k=5,
                    )
                except Exception as exc:
                    st.error(
                        "Unable to complete your request right now (API or retrieval error). "
                        f"Details: {exc}"
                    )
                    st.stop()

    res = st.session_state.get("last_result")
    if res:
        if res.get("calculator_fallback_notice"):
            st.info(
                f"Calculator could not solve directly ({res['calculator_fallback_notice']}). "
                "Falling back to textbook explanation:"
            )

        if res["mode"] == "calculator":
            st.subheader(f"🧮 {res['formula_name']}")
            st.markdown(f"**Formula:** `{res['symbolic_formula']}`")
            st.markdown(
                "**Substituted values:** "
                + ", ".join(f"`{k} = {v:g}`" for k, v in res["substituted"].items())
            )
            st.success(f"**Result:** {res['result_formatted']}")

            with st.expander("Calculation steps"):
                for step in res["steps"]:
                    st.write(f"- {step}")

            chk = res["crosscheck"]
            if chk["agree"]:
                st.caption(f"Cross-check agrees: {chk['detail']}")
            else:
                st.warning(f"Cross-check discrepancy: {chk['detail']}")

            cite = res["citation"]
            if cite.get("confirmed"):
                st.markdown(f"**Formula source:** {cite['rendered']}")
            else:
                st.warning("formula source not confirmed")
        else:
            check = res["citation_check"]
            if not check["valid"]:
                st.warning(check.get("warning", "Citation check failed."))
            elif check["cited"]:
                st.success(f"Citations verified ({len(check['cited'])} reference(s)).")

            st.subheader("Answer")
            st.markdown(res["answer"])

        st.subheader("Sources (Top 5 Retrieved Passages)")
        for src in res.get("sources", []):
            label = (
                f"[{src['id']}] {src['book']} · p. {src['page']} · "
                f"{src['section']} (score {src['score']:.4f})"
            )
            with st.expander(label):
                st.write(src["preview"])
                if st.checkbox(
                    "Preview cited PDF page",
                    key=f"preview_{src['id']}_{src['book']}_{src['page']}",
                ):
                    pdf_path = Path(src["book"])
                    if pdf_path.exists():
                        png_bytes = render_page_png(pdf_path.read_bytes(), int(src["page"]))
                        st.image(
                            png_bytes,
                            caption=f"{src['book']} — Page {src['page']}",
                            use_container_width=True,
                        )
                    else:
                        st.info("PDF file not found locally for page preview.")

with tab_quiz:
    st.caption("Generate grounded multiple-choice practice questions from the textbooks.")
    with st.form("quiz_form"):
        quiz_topic = st.text_input(
            "Topic",
            placeholder="e.g., Zener diode, Thevenin's Theorem, RC time constant",
        )
        num_q = st.slider("Number of questions", min_value=1, max_value=5, value=3)
        gen_clicked = st.form_submit_button("Generate Quiz", type="primary")

    if gen_clicked:
        if not quiz_topic.strip():
            st.warning("Please enter a topic.")
        else:
            with st.spinner("Generating quiz from textbook passages..."):
                try:
                    st.session_state["last_quiz"] = generate_quiz(
                        topic=quiz_topic.strip(), num_questions=num_q
                    )
                except Exception as exc:
                    st.error(f"Could not generate quiz: {exc}")
                    st.stop()

    quiz_data = st.session_state.get("last_quiz")
    if quiz_data and quiz_data.get("questions"):
        st.subheader(f"Quiz: {quiz_data['topic']}")
        user_choices: dict[int, str] = {}
        for idx, q in enumerate(quiz_data["questions"]):
            st.markdown(f"**Q{idx + 1}. {q['question']}**")
            user_choices[idx] = st.radio(
                f"Select answer for Q{idx + 1}",
                options=q["options"],
                key=f"quiz_q_{idx}_{quiz_data['topic']}",
                label_visibility="collapsed",
            )

        if st.button("Check Answers"):
            score = 0
            for idx, q in enumerate(quiz_data["questions"]):
                chosen = (user_choices.get(idx) or "")[:1].upper()
                if chosen == q["correct"]:
                    score += 1
                    st.success(f"Q{idx + 1}: Correct! {q['explanation']} {q['citation']}")
                else:
                    st.error(
                        f"Q{idx + 1}: Incorrect (Correct: {q['correct']}). "
                        f"{q['explanation']} {q['citation']}"
                    )
            st.info(f"**Score: {score} / {len(quiz_data['questions'])}**")

with tab_pdf:
    st.caption("Upload a PDF, enter a page number, and extract all text using PyMuPDF.")
    uploaded_file = st.file_uploader("Upload a PDF file", type=["pdf"])

    if uploaded_file is not None:
        pdf_bytes = uploaded_file.getvalue()
        try:
            info = get_pdf_info(pdf_bytes)
            total_pages = int(info["page_count"])
        except Exception as exc:
            st.error(f"Could not read PDF: {exc}")
            st.stop()

        page_number = st.number_input(
            "Page number", min_value=1, max_value=max(1, total_pages), value=1, step=1
        )
        show_preview = st.checkbox("Show page preview", value=False)
        extracted_text = extract_page_text(pdf_bytes, int(page_number))

        if show_preview:
            col_t, col_p = st.columns([1.3, 1])
            with col_t:
                st.text_area("Extracted Content", value=extracted_text, height=500)
            with col_p:
                st.image(render_page_png(pdf_bytes, int(page_number)), use_container_width=True)
        else:
            st.text_area("Extracted Content", value=extracted_text, height=500)

        stem = Path(uploaded_file.name).stem
        st.download_button(
            label="Download extracted text (.txt)",
            data=extracted_text.encode("utf-8"),
            file_name=f"{stem}_page_{int(page_number)}.txt",
            mime="text/plain",
        )
