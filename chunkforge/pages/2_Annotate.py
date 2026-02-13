import streamlit as st
from chunkforge.core.database import db_session
from chunkforge.core.models import Document, Chunk, Edge, RegulatoryNode
from chunkforge.core.constants import (
    CONTENT_ARCHETYPES, CONFIDENCE_TIERS, AUDIENCE_SCOPES,
    RELATIONSHIP_TYPES, COMPLIANCE_IMPACT_LEVELS, ENFORCEMENT_RISK_LEVELS
)
import uuid

st.title("Chunk Annotation")
st.markdown("Curate metadata and map relationships for individual semantic units.")

# Sidebar: Selection
st.sidebar.subheader("Navigation")
docs = db_session.query(Document).all()
doc_titles = {doc.id: doc.title for doc in docs}

# Metadata Reference
with st.sidebar.expander("Metadata Reference"):
    st.markdown("### Archetypes")
    for k, v in CONTENT_ARCHETYPES.items():
        st.markdown(f"**{k.title()}**: {v}")
    st.markdown("### Relationships")
    for k, v in RELATIONSHIP_TYPES.items():
        st.markdown(f"**{k}**: {v}")
    st.markdown("### Confidence Tiers")
    for k, v in CONFIDENCE_TIERS.items():
        st.markdown(f"**{k.title()}**: {v}")

if not docs:
    st.sidebar.warning("No documents found.")
else:
    selected_doc_id = st.sidebar.selectbox("Select Document", options=list(doc_titles.keys()), format_func=lambda x: doc_titles[x])

    if selected_doc_id:
        chunks = db_session.query(Chunk).filter_by(document_id=selected_doc_id).order_by(Chunk.sequence_order).all()
        chunk_labels = {c.id: f"Chunk {c.sequence_order}: {c.semantic_anchor}" for c in chunks}
        selected_chunk_id = st.sidebar.selectbox("Select Chunk", options=list(chunk_labels.keys()), format_func=lambda x: chunk_labels[x])

        if selected_chunk_id:
            chunk = db_session.get(Chunk, selected_chunk_id)
            
            # Header Info
            st.subheader(f"Editing: {chunk.semantic_anchor}")
            
            # Layout: Preview vs Editor
            col_preview, col_editor = st.columns([1, 1], gap="large")
            
            with col_preview:
                st.markdown("##### Source Text")
                with st.container(border=True):
                    st.markdown(f'<div style="height: 600px; overflow-y: auto; padding: 10px; font-size: 0.9rem; line-height: 1.6;">{chunk.text}</div>', unsafe_allow_html=True)

            with col_editor:
                st.markdown("##### Metadata Editor")
                # Tabs for Metadata
                tab1, tab2, tab3, tab4, tab5 = st.tabs([
                    "Taxonomy", "Compliance", "Retrieval", "Graph", "History"
                ])

                with tab1:
                    with st.form("classification_form", border=False):
                        archetype_options = list(CONTENT_ARCHETYPES.keys())
                        archetype = st.selectbox("Content Archetype", options=archetype_options, index=archetype_options.index(chunk.content_archetype) if chunk.content_archetype in archetype_options else 0, help=CONTENT_ARCHETYPES.get(chunk.content_archetype, "Select the functional role of this chunk."))
                        domain_tags = st.text_input("Domain Tags (comma separated)", value=", ".join(chunk.domain_tags or []))
                        entity_refs = st.text_input("Entity References", value=", ".join(chunk.entity_references or []))
                        
                        if st.form_submit_button("Update Taxonomy", type="primary"):
                            chunk.content_archetype = archetype
                            chunk.domain_tags = [t.strip() for t in domain_tags.split(",") if t.strip()]
                            chunk.entity_references = [t.strip() for t in entity_refs.split(",") if t.strip()]
                            db_session.commit()
                            st.toast("Taxonomy updated.")

                with tab2:
                    with st.form("legal_form", border=False):
                        risk_options = list(ENFORCEMENT_RISK_LEVELS.keys())
                        risk_level = st.selectbox("Regulatory Risk", options=risk_options, index=risk_options.index(chunk.regulatory_risk_level) if chunk.regulatory_risk_level in risk_options else 0, help="Categorization of external enforcement danger.")
                        disclaimer = st.text_area("Legal Disclaimer", value=chunk.requires_disclaimer or "")
                        
                        col_l1, col_l2 = st.columns(2)
                        with col_l1:
                            fair_lending = st.checkbox("Fair Lending Sensitive", value=chunk.fair_lending_sensitive, help="Check if content could impact fair lending compliance analysis.")
                            pii = st.checkbox("PII Sensitivity", value=chunk.pii_sensitivity, help="Check if content contains Personally Identifiable Information.")
                        with col_l2:
                            not_customer = st.checkbox("Internal Only", value=chunk.not_for_customer, help="Restrict this chunk from customer-facing downstream systems.")
                            legal_hold = st.checkbox("Legal Hold", value=chunk.legal_hold, help="Protect this chunk from automated deletion or modification.")
                        
                        if st.form_submit_button("Update Compliance", type="primary"):
                            chunk.regulatory_risk_level = risk_level
                            chunk.requires_disclaimer = disclaimer
                            chunk.fair_lending_sensitive = fair_lending
                            chunk.pii_sensitivity = pii
                            chunk.not_for_customer = not_customer
                            chunk.legal_hold = legal_hold
                            db_session.commit()
                            st.toast("Compliance data updated.")

                with tab3:
                    with st.form("retrieval_form", border=False):
                        canonical = st.text_area("Canonical Queries (one per line)", value="\n".join(chunk.canonical_queries or []), help="Questions this chunk answers perfectly.")
                        anti = st.text_area("Anti-Queries", value="\n".join(chunk.anti_queries or []), help="Queries that should specifically NOT retrieve this.")
                        preamble = st.text_area("Reasoning Preamble", value=chunk.context_preamble or "", help="Text injected before the chunk to assist LLM reasoning.")
                        priority = st.slider("Retrieval Priority", 0.1, 3.0, value=chunk.retrieval_priority or 1.0)
                        
                        if st.form_submit_button("Update Retrieval", type="primary"):
                            chunk.canonical_queries = [l.strip() for l in canonical.split("\n") if l.strip()]
                            chunk.anti_queries = [l.strip() for l in anti.split("\n") if l.strip()]
                            chunk.context_preamble = preamble
                            chunk.retrieval_priority = priority
                            db_session.commit()
                            st.toast("Retrieval hints updated.")

                with tab4:
                    st.markdown("###### Relationship Mapping")
                    
                    # Existing
                    outgoing = db_session.query(Edge).filter_by(source_anchor=chunk.semantic_anchor).all()
                    incoming = db_session.query(Edge).filter_by(target_anchor=chunk.semantic_anchor).all()
                    
                    for edge in outgoing:
                        st.caption(f"Outgoing: {edge.relationship_type.replace('_', ' ')} → {edge.target_anchor}")
                    for edge in incoming:
                        st.caption(f"Incoming: {edge.source_anchor} → {edge.relationship_type.replace('_', ' ')}")

                    st.divider()
                    st.markdown("###### Add Connection")
                    all_chunks = db_session.query(Chunk).all()
                    all_anchors = [c.semantic_anchor for c in all_chunks if c.semantic_anchor != chunk.semantic_anchor]
                    
                    with st.form("new_relationship_form", border=False):
                        target_anchor = st.selectbox("Target Anchor", options=all_anchors)
                        rel_options = list(RELATIONSHIP_TYPES.keys())
                        rel_type = st.selectbox("Type", options=rel_options, help="Define the nature of the link between these two chunks.")
                        justification = st.text_input("Logic / Justification", help="Why does this connection exist?")
                        
                        if st.form_submit_button("Add Edge", type="primary"):
                            new_edge = Edge(
                                id=str(uuid.uuid4()),
                                source_anchor=chunk.semantic_anchor,
                                target_anchor=target_anchor,
                                relationship_type=rel_type,
                                justification=justification
                            )
                            db_session.add(new_edge)
                            db_session.commit()
                            st.toast("Graph relation added.")
                            st.rerun()

                with tab5:
                    st.subheader("Lifecycle Status")
                    with st.form("lifecycle_form", border=False):
                        maturity = st.select_slider("Annotation Maturity", options=[0, 1, 2, 3, 4], value=chunk.annotation_maturity or 0)
                        cadence = st.number_input("Review Cadence (days)", value=chunk.validation_cadence_days or 90)
                        
                        if st.form_submit_button("Update Lifecycle", type="primary"):
                            chunk.annotation_maturity = maturity
                            chunk.validation_cadence_days = cadence
                            db_session.commit()
                            st.toast("Status updated.")
        else:
            st.info("Start by ingesting a document or selecting one from the navigation sidebar.")
