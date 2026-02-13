import streamlit as st
import os
import uuid
from datetime import datetime
from chunkforge.core.text_extraction import extract_text
from chunkforge.core.chunking import semantic_chunking, generate_chunk_metadata
from chunkforge.core.database import db_session
from chunkforge.core.models import Document, Chunk
from chunkforge.core.constants import DOCUMENT_STATUSES, AUDIENCE_SCOPES, CONFIDENCE_TIERS

st.title("Document Ingestion")
st.markdown("Upload and process documents into semantic chunks.")

# Metadata Reference
with st.sidebar.expander("Metadata Reference"):
    st.markdown("### Document Status")
    for k, v in DOCUMENT_STATUSES.items():
        st.markdown(f"**{k.title()}**: {v}")
    st.markdown("### Target Audience")
    for k, v in AUDIENCE_SCOPES.items():
        st.markdown(f"**{k}**: {v}")
    st.markdown("### Confidence Tiers")
    for k, v in CONFIDENCE_TIERS.items():
        st.markdown(f"**{k.title()}**: {v}")

# Step 1: File Upload
st.subheader("1. File Upload")
uploaded_file = st.file_uploader("Select a PDF, DOCX, TXT, or MD file", type=["pdf", "docx", "txt", "md"])

if uploaded_file:
    file_details = {"FileName": uploaded_file.name, "FileType": uploaded_file.type}
    file_ext = uploaded_file.name.split('.')[-1].lower()
    
    # Save file temporarily to extract text
    temp_dir = "temp"
    if not os.path.exists(temp_dir):
        os.makedirs(temp_dir)
    
    file_path = os.path.join(temp_dir, uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    
    # Step 2: Extract and Chunk
    with st.spinner("Extracting text and generating chunks..."):
        try:
            raw_text = extract_text(file_path, file_ext)
            st.session_state['raw_text'] = raw_text
            
            # Step 2.1: Document Metadata Form
            st.divider()
            st.subheader("2. Document Identification")
            
            with st.container(border=True):
                col1, col2 = st.columns(2)
                with col1:
                    title = st.text_input("Document Title", value=uploaded_file.name)
                    doc_slug = st.text_input("Semantic slug (e.g. respa-escrow-review)", value=uploaded_file.name.split('.')[0].lower().replace(" ", "-"))
                    status_options = list(DOCUMENT_STATUSES.keys())
                    status = st.selectbox("Status", options=status_options, index=status_options.index("active") if "active" in status_options else 0, help="The current lifecycle state of this document.")
                    version = st.text_input("Version", value="1.0")
                
                with col2:
                    audience_options = list(AUDIENCE_SCOPES.keys())
                    audience = st.selectbox("Target Audience", options=audience_options, help="Who is the primary consumer of this information?")
                    confidence_options = list(CONFIDENCE_TIERS.keys())
                    confidence = st.selectbox("Authoritative Tier", options=confidence_options, help="How much weight should be given to this source?")
                    jurisdiction = st.text_input("Jurisdiction Scope", value="federal")
                    domain = st.text_input("Taxonomy Path", placeholder="e.g. Servicing > Escrow > Analysis")

            # Step 2.2: Chunking Parameters
            st.subheader("3. Chunking Strategy")
            with st.container(border=True):
                col_s1, col_s2, col_s3 = st.columns(3)
                with col_s1:
                    similarity_threshold = st.slider("Semantic Split Threshold", 0.0, 1.0, 0.5)
                with col_s2:
                    max_chunk_size = st.number_input("Maximum Characters", 100, 5000, 1500)
                with col_s3:
                    min_chunk_size = st.number_input("Minimum Characters", 10, 1000, 200)

                if st.button("Generate Chunks"):
                    chunks_text = semantic_chunking(raw_text, similarity_threshold, max_chunk_size, min_chunk_size)
                    st.session_state['proposed_chunks'] = chunks_text
                    st.info(f"Analysis complete: {len(chunks_text)} semantic chunks identified.")

            # Step 3: Review Chunks
            if 'proposed_chunks' in st.session_state:
                st.divider()
                st.subheader("4. Boundary Review")
                proposed_chunks = st.session_state['proposed_chunks']
                
                for i, chunk_text in enumerate(proposed_chunks):
                    with st.expander(f"Chunk {i+1} — {len(chunk_text)} chars"):
                        st.text_area(f"Content", value=chunk_text, height=200, key=f"chunk_{i}", label_visibility="collapsed")
                
                if st.button("Finalize and Save to Library", type="primary"):
                    doc_id = str(uuid.uuid4())
                    new_doc = Document(
                        id=doc_id,
                        title=title,
                        source_filename=uploaded_file.name,
                        source_format=file_ext,
                        status=status,
                        version=version,
                        audience_scope=audience,
                        confidence_tier=confidence,
                        jurisdiction=jurisdiction,
                        domain_taxonomy=domain
                    )
                    db_session.add(new_doc)
                    
                    for i, chunk_text in enumerate(proposed_chunks):
                        meta = generate_chunk_metadata(doc_id, chunk_text, i+1, doc_slug)
                        new_chunk = Chunk(
                            id=meta['id'],
                            document_id=doc_id,
                            semantic_anchor=meta['semantic_anchor'],
                            content_hash=meta['content_hash'],
                            sequence_order=meta['sequence_order'],
                            text=chunk_text
                        )
                        db_session.add(new_chunk)
                    
                    db_session.commit()
                    st.success("Document library updated.")
                    
        except Exception as e:
            st.error(f"Processing Error: {e}")
        finally:
            if os.path.exists(file_path):
                os.remove(file_path)
