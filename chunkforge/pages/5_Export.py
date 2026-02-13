import streamlit as st
import json
from chunkforge.core.database import db_session
from chunkforge.core.models import Document
from chunkforge.core.export import export_document_to_jsonl, export_chunk_to_json

st.title("Export Pipeline")
st.markdown("Generate self-contained artifacts for downstream RAG integration.")

docs = db_session.query(Document).all()
doc_options = {doc.id: doc.title for doc in docs}

if not doc_options:
    st.info("No document library found. Please ingest source files first.")
else:
    selected_doc_id = st.selectbox("Select Target Document", options=list(doc_options.keys()), format_func=lambda x: doc_options[x])

    if selected_doc_id:
        doc = db_session.get(Document, selected_doc_id)
        
        st.subheader("Configuration")
        with st.container(border=True):
            col_f, col_v = st.columns(2)
            with col_f:
                format_opt = st.radio("Artifact Format", options=["JSON Lines (JSONL)", "Structured JSON", "Markdown Documentation"], horizontal=False)
            with col_v:
                st.info("Each chunk will include pre-assembled 'embedding_text' and 'context_manifest' for optimized retrieval.")

        if st.button("Initialize Assembly", type="primary"):
            if "JSON Lines" in format_opt:
                export_data = export_document_to_jsonl(selected_doc_id)
                st.download_button(
                    label="Download JSONL Artifact",
                    data=export_data,
                    file_name=f"{doc.title.replace(' ', '_').lower()}.jsonl",
                    mime="application/x-jsonlines"
                )
                with st.expander("Preview (First 1000 chars)"):
                    st.code(export_data[:1000] + "...", language="json")
                
            elif "Structured JSON" in format_opt:
                from chunkforge.core.models import Chunk
                chunks = db_session.query(Chunk).filter_by(document_id=selected_doc_id).all()
                full_json = [export_chunk_to_json(c.id) for c in chunks]
                export_data = json.dumps(full_json, indent=2)
                st.download_button(
                    label="Download JSON Portfolio",
                    data=export_data,
                    file_name=f"{doc.title.replace(' ', '_').lower()}.json",
                    mime="application/json"
                )
                st.json(full_json[0])
                
            elif "Markdown" in format_opt:
                st.warning("Markdown documentation generator is currently in development.")
