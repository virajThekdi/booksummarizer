import os
import tempfile
import streamlit as st

from hrke.pipeline import HRKEPipeline
from hrke.config import MAX_PDF_SIZE_MB

st.set_page_config(
    page_title="BookSummirzer — Smart Book Generator",
    page_icon="book",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    .stApp { max-width: 100%; }
    .block-container { padding: 1rem 1rem 2rem; }
    @media (min-width: 768px) {
        .block-container { padding: 2rem 4rem; }
    }
    h1 { font-size: 1.5rem !important; }
    @media (min-width: 768px) { h1 { font-size: 2rem !important; } }
    .stStatus { margin: 1rem 0; }
    footer { display: none; }
</style>
""", unsafe_allow_html=True)

st.title("BookSummirzer")
st.markdown(
    "Upload a PDF book and get a **smart structured summary** built by the "
    "Hierarchical Reasoning Knowledge Engine (HRKE)."
)

with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "OpenRouter API Key",
        type="password",
        help="Get a free key at https://openrouter.ai/keys",
        value=os.getenv("OPENROUTER_API_KEY", ""),
    )
    if not api_key:
        st.warning("API key required.")
    else:
        st.success("API key set")
    st.caption("v0.2.0 — HRKE Vectorless RAG")

MAX_SIZE = MAX_PDF_SIZE_MB * 1024 * 1024

uploaded_file = st.file_uploader(
    "Choose a PDF file",
    type="pdf",
    help=f"Maximum file size: {MAX_PDF_SIZE_MB} MB",
)

if uploaded_file:
    file_size = uploaded_file.size
    if file_size > MAX_SIZE:
        st.error(f"File too large ({file_size / 1024 / 1024:.1f} MB). Maximum is {MAX_PDF_SIZE_MB} MB.")
        st.stop()
    st.caption(f"{uploaded_file.name} — {file_size / 1024 / 1024:.1f} MB")

if uploaded_file and st.button("Generate Smart Book", type="primary"):
    if not api_key:
        st.error("Please enter your OpenRouter API key in the sidebar first.")
        st.stop()

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(uploaded_file.getvalue())
        tmp_path = tmp.name

    output_path = None
    status_placeholder = st.empty()

    try:
        with status_placeholder.status("Processing...", expanded=True) as status:
            def on_progress(msg: str, pct: int):
                status.update(label=f"**{pct}%** — {msg}", state="running" if pct < 100 else "complete")

            pipeline = HRKEPipeline(api_key=api_key, progress_callback=on_progress)
            output_path = pipeline.run(tmp_path)

            status.update(label="**100% — Complete!**", state="complete")

        status_placeholder.empty()

        st.success("Smart book generated successfully!")
        with open(output_path, "rb") as f:
            st.download_button(
                label="Download Smart Book PDF",
                data=f,
                file_name=os.path.basename(output_path),
                mime="application/pdf",
                use_container_width=True,
            )

    except ValueError as e:
        st.error(str(e))
    except Exception as e:
        st.error(f"An unexpected error occurred. Please try again.")
        import logging
        logging.getLogger().exception("Pipeline failed")

    finally:
        os.unlink(tmp_path)

else:
    st.info("Upload a PDF and click the button to generate your smart book.")
