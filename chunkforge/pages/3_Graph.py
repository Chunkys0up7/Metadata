import streamlit as st
from streamlit_agraph import agraph, Node, Edge as AgEdge, Config
from chunkforge.core.database import db_session
from chunkforge.core.models import Chunk, Edge, Document

st.title("Relationship Graph")
st.markdown("Visualize semantic connections across the document library.")

# Filters
docs = db_session.query(Document).all()
doc_options = {doc.id: doc.title for doc in docs}
selected_doc = st.sidebar.selectbox("Document Filter", options=["All"] + list(doc_options.keys()), format_func=lambda x: "All Documents" if x == "All" else doc_options[x])

# Build graph data
chunks_query = db_session.query(Chunk)
if selected_doc != "All":
    chunks_query = chunks_query.filter_by(document_id=selected_doc)
chunks = chunks_query.all()
edges = db_session.query(Edge).all()

# Prepare Agraph components
nodes = []
ag_edges = []
chunk_anchors = {c.semantic_anchor for c in chunks}

for c in chunks:
    nodes.append(Node(
        id=c.semantic_anchor, 
        label=c.semantic_anchor, 
        size=15 + (c.annotation_maturity or 0) * 5,
        title=c.text[:300],
        color="#005EB8" if c.annotation_maturity > 2 else "#ADB5BD"
    ))

for e in edges:
    if e.source_anchor in chunk_anchors and e.target_anchor in chunk_anchors:
        ag_edges.append(AgEdge(
            source=e.source_anchor, 
            target=e.target_anchor, 
            label=e.relationship_type.replace('_', ' '),
            color="#6C757D"
        ))

config = Config(
    width=1200, 
    height=800, 
    directed=True, 
    nodeHighlightBehavior=True, 
    highlightColor="#FFC107",
    collapsible=False,
    node={'labelProperty': 'label'},
    link={'labelProperty': 'label', 'renderLabel': True}
)

if nodes:
    st.info(f"Displaying {len(nodes)} semantic anchors and {len(ag_edges)} established relationships.")
    agraph(nodes=nodes, edges=ag_edges, config=config)
else:
    st.info("No nodes available for current filter.")
