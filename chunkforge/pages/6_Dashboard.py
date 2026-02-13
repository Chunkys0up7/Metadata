import streamlit as st
from chunkforge.core.database import db_session
from chunkforge.core.models import Document, Chunk, Edge, RegulatoryNode
import pandas as pd

st.title("Analytics Dashboard")
st.markdown("Overview of the chunk library health and annotation progress.")

# Key Performance Indicators
col1, col2, col3, col4 = st.columns(4)

total_docs = db_session.query(Document).count()
total_chunks = db_session.query(Chunk).count()
total_edges = db_session.query(Edge).count()
total_regs = db_session.query(RegulatoryNode).count()

with col1:
    st.metric("Total Documents", total_docs)
with col2:
    st.metric("Semantic Chunks", total_chunks)
with col3:
    st.metric("Established Edges", total_edges)
with col4:
    st.metric("Regulations", total_regs)

st.divider()

if total_chunks > 0:
    st.subheader("Library Insights")
    
    col_g1, col_g2 = st.columns([2, 1])
    
    with col_g1:
        st.markdown("###### Annotation Maturity Distribution")
        maturity_data = db_session.query(Chunk.annotation_maturity).all()
        maturity_df = pd.DataFrame(maturity_data, columns=["maturity"])
        maturity_counts = maturity_df['maturity'].value_counts().sort_index()
        # Ensure all levels 0-4 are present
        for i in range(5):
            if i not in maturity_counts:
                maturity_counts[i] = 0
        maturity_counts = maturity_counts.sort_index()
        st.bar_chart(maturity_counts, color="#005EB8")

    with col_g2:
        st.markdown("###### Library Health")
        # Orphan Chunks
        all_chunks = db_session.query(Chunk).all()
        chunk_anchors = {c.semantic_anchor for c in all_chunks}
        edge_anchors = set()
        for e in db_session.query(Edge).all():
            edge_anchors.add(e.source_anchor)
            edge_anchors.add(e.target_anchor)
        
        orphans = chunk_anchors - edge_anchors
        st.metric("Orphan Nodes", len(orphans), delta=-len(orphans) if len(orphans) > 0 else 0, delta_color="inverse")
        
        # Low Maturity
        low_maturity = db_session.query(Chunk).filter(Chunk.annotation_maturity < 2).count()
        st.metric("Sub-authoritative Chunks", low_maturity, help="Maturity level below 2")

    if orphans:
        with st.expander("Orphan Node Registry"):
            st.markdown("The following semantic anchors have no established relationships in the graph.")
            for o in sorted(list(orphans)):
                st.code(o)

else:
    st.info("No data available. Proceed to the Ingestion page to begin.")
