# CLAUDE.md — Document Metadata & Relationship Annotation System

## Project Identity

**Name**: ChunkForge  
**Purpose**: A lightweight admin tool for ingesting documents, semantically chunking them, annotating chunks with rich metadata, defining typed relationships (edges) between chunks, and exporting annotated chunks with full context for downstream embedding and RAG pipelines.  
**Stack**: Python 3.11+, Streamlit, SQLite (via SQLAlchemy), NetworkX (graph operations), spaCy (NLP), sentence-transformers (semantic chunking)  
**UI Framework**: Streamlit — chosen deliberately for speed and correctness over polish. This is an internal admin tool, not a consumer product.

---

## Critical Design Principle

**Metadata must travel with the chunk.** Every export format (JSON, JSONL, markdown) must produce self-contained chunk records where ALL metadata, relationship context, and retrieval hints are embedded directly in the output. A downstream system receiving a chunk export should need NOTHING ELSE to understand the chunk's full context. This is the single most important invariant in the entire system.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                   Streamlit UI                       │
│  ┌──────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │ Document  │  │   Chunk      │  │ Relationship  │  │
│  │ Ingestion │  │  Annotation  │  │    Graph      │  │
│  │ & Chunking│  │   Editor     │  │   Explorer    │  │
│  └─────┬─────┘  └──────┬───────┘  └───────┬───────┘  │
│        │               │                  │          │
│  ┌─────▼───────────────▼──────────────────▼───────┐  │
│  │              Core Data Layer                    │  │
│  │   SQLite (docs, chunks, metadata, edges)        │  │
│  │   NetworkX (in-memory graph for traversal)      │  │
│  └────────────────────┬───────────────────────────┘  │
│                       │                              │
│  ┌────────────────────▼───────────────────────────┐  │
│  │            Export Pipeline                       │  │
│  │   Chunk + Context Assembly → JSON/JSONL/MD      │  │
│  └─────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

---

## Data Model (SQLite via SQLAlchemy)

### IMPORTANT: Follow this schema exactly. Do not deviate or simplify.

### Table: `documents`
```python
class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True)           # UUID
    title = Column(String, nullable=False)
    source_filename = Column(String)
    source_format = Column(String)                   # pdf, docx, md, txt, html
    ingestion_date = Column(DateTime, default=datetime.utcnow)
    effective_date = Column(Date, nullable=True)      # when content becomes active
    expiry_date = Column(Date, nullable=True)         # when content sunsets
    version = Column(String, default="1.0")
    status = Column(String, default="active")         # active, superseded, archived, draft
    authoring_entity = Column(String)                 # who wrote it
    jurisdiction = Column(String, nullable=True)      # federal, state:MD, etc.
    audience_scope = Column(String, default="internal-ops")  # internal-ops, customer-facing-agent, compliance-team, customer-direct
    confidence_tier = Column(String, default="operational")  # authoritative, interpretive, operational, informal
    domain_taxonomy = Column(String)                  # Servicing > Escrow > Analysis
    notes = Column(Text, nullable=True)

    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")
```

### Table: `chunks`
```python
class Chunk(Base):
    __tablename__ = "chunks"

    id = Column(String, primary_key=True)             # UUID
    document_id = Column(String, ForeignKey("documents.id"), nullable=False)
    semantic_anchor = Column(String, unique=True, nullable=False)  # human-readable stable ID
    content_hash = Column(String, nullable=False)      # SHA-256 of normalized text
    sequence_order = Column(Integer, nullable=False)   # position in document
    text = Column(Text, nullable=False)                # the actual chunk content
    section_path = Column(String)                      # Document > Section > Subsection

    # Classification metadata
    content_archetype = Column(String)                 # definition, procedure, policy, criteria, exception, example, calculation, reference, guidance, script
    domain_tags = Column(JSON, default=list)           # list of taxonomy tags
    entity_references = Column(JSON, default=list)     # systems, teams, roles mentioned

    # Legal/regulatory metadata
    governing_regulations = Column(JSON, default=list) # list of citation strings
    regulatory_risk_level = Column(String, nullable=True)  # high, medium, low
    requires_disclaimer = Column(Text, nullable=True)  # disclaimer text if surfaced to customer
    disclosure_obligations = Column(Text, nullable=True)
    fair_lending_sensitive = Column(Boolean, default=False)
    pii_sensitivity = Column(Boolean, default=False)
    not_for_customer = Column(Boolean, default=False)
    legal_hold = Column(Boolean, default=False)

    # Retrieval engineering metadata
    canonical_queries = Column(JSON, default=list)     # questions this chunk answers
    anti_queries = Column(JSON, default=list)          # questions this chunk should NOT answer
    required_context = Column(JSON, default=list)      # list of semantic_anchor IDs that must co-retrieve
    mutual_exclusion = Column(JSON, default=list)      # list of semantic_anchor IDs to suppress
    context_preamble = Column(Text, nullable=True)     # admin-authored framing statement
    embedding_text_override = Column(Text, nullable=True)  # alternative text for embedding
    retrieval_priority = Column(Float, default=1.0)    # weight for boosting/suppressing

    # Lifecycle
    annotation_maturity = Column(Integer, default=0)   # 0-4 maturity level
    last_validated = Column(DateTime, nullable=True)
    validation_cadence_days = Column(Integer, default=90)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    document = relationship("Document", back_populates="chunks")
```

### Table: `edges`
```python
class Edge(Base):
    __tablename__ = "edges"

    id = Column(String, primary_key=True)              # UUID
    source_anchor = Column(String, ForeignKey("chunks.semantic_anchor"), nullable=False)
    target_anchor = Column(String, ForeignKey("chunks.semantic_anchor"), nullable=False)

    relationship_type = Column(String, nullable=False)  # see RELATIONSHIP_TYPES below
    direction = Column(String, default="forward")       # forward, bidirectional
    strength = Column(String, default="strong")         # definitive, strong, suggestive

    # Legal/compliance
    regulatory_basis = Column(String, nullable=True)    # citation supporting this edge
    compliance_impact = Column(String, nullable=True)   # blocking, material, informational

    # Provenance
    created_by = Column(String, default="admin")
    created_at = Column(DateTime, default=datetime.utcnow)
    justification = Column(Text, nullable=True)         # why this edge exists
    last_validated = Column(DateTime, nullable=True)
    validation_cadence_days = Column(Integer, default=90)

    # Lifecycle
    status = Column(String, default="active")           # active, under_review, deprecated
    effective_from = Column(Date, nullable=True)
    effective_until = Column(Date, nullable=True)
```

### Table: `regulatory_nodes`
```python
class RegulatoryNode(Base):
    __tablename__ = "regulatory_nodes"

    id = Column(String, primary_key=True)              # UUID
    citation = Column(String, unique=True, nullable=False)  # "12 CFR § 1024.17(c)(2)"
    common_name = Column(String)                        # "RESPA Escrow Account Analysis"
    regulatory_body = Column(String)                    # CFPB, OCC, state authority
    jurisdiction = Column(String)                       # federal, state:MD
    effective_date = Column(Date, nullable=True)
    last_amended = Column(Date, nullable=True)
    enforcement_risk = Column(String, default="medium") # high, medium, low
    source_uri = Column(String, nullable=True)          # link to full regulation text
    notes = Column(Text, nullable=True)
```

### RELATIONSHIP_TYPES — Closed Enum (enforce strictly)
```python
RELATIONSHIP_TYPES = {
    # Governance
    "governed_by": "This chunk is subject to the rules/regulations in the target",
    "implements": "This chunk is the concrete implementation of the target policy",
    "constrained_by": "This chunk's actions are constrained by conditions in the target",
    "exempted_from": "This chunk describes an exemption from the target rule",

    # Temporal
    "supersedes": "This chunk replaces the target (target is older)",
    "amends": "This chunk partially modifies the target",
    "effective_after": "This chunk only applies after a condition in the target",

    # Structural
    "elaborates": "This chunk provides detail for the target",
    "summarizes": "This chunk abstracts the target",
    "prerequisite_for": "Target requires this chunk to be understood/completed first",
    "alternative_to": "Different approach to the same outcome as the target",

    # Conflict
    "contradicts": "Direct conflict with the target",
    "tension_with": "Not a direct contradiction but creates ambiguity with target",
    "resolves": "This chunk resolves a contradiction involving the target",

    # Process
    "triggers": "Completing this chunk initiates the target process",
    "feeds_into": "Output of this chunk is input to the target",
    "escalates_to": "When this chunk fails/hits exception, go to target",
    "parallel_with": "These chunks can/should happen concurrently",
}
```

---

## Semantic Chunking Pipeline

### Step 1: Text Extraction
- Use `python-docx` for DOCX, `pymupdf` (fitz) for PDF, built-in for TXT/MD
- Preserve heading hierarchy as section paths
- Extract tables as structured text

### Step 2: Algorithmic Chunking
Use sentence-transformers to compute semantic similarity between consecutive paragraphs. Split where similarity drops below a configurable threshold.

```python
# Chunking approach (conceptual — implement this logic)
# 1. Split document into paragraphs
# 2. Compute embeddings for each paragraph using sentence-transformers (all-MiniLM-L6-v2)
# 3. Calculate cosine similarity between consecutive paragraph embeddings
# 4. Split at points where similarity drops below threshold (default: 0.5, configurable)
# 5. Also split at heading boundaries (H1, H2, H3 always create a new chunk)
# 6. Enforce max chunk size (default: 1500 chars) — split large chunks at sentence boundaries
# 7. Enforce min chunk size (default: 200 chars) — merge tiny chunks with neighbors
```

### Step 3: Admin Review
- Display proposed chunks in the Streamlit UI with boundary markers
- Admin can: merge adjacent chunks, split a chunk at a cursor position, adjust boundaries
- Admin can pin boundaries (persisted, respected on re-chunk)

### Step 4: Anchor Assignment
- Auto-generate semantic anchors from document structure: `{doc-slug}.{section-slug}.chunk-{n}`
- Admin can override with a human-readable anchor
- Validate uniqueness before saving

---

## Streamlit UI Structure

### IMPORTANT: Build as a multi-page Streamlit app. Use `st.navigation()` or page files in a `pages/` directory.

### Page 1: Document Ingestion (`pages/1_Ingest.py`)
- File uploader (PDF, DOCX, TXT, MD)
- Document-level metadata form (title, status, audience, confidence tier, domain taxonomy, jurisdiction, etc.)
- "Chunk Document" button → runs chunking pipeline
- Shows preview of proposed chunks with similarity scores at boundaries
- Admin can adjust chunk boundaries (merge/split buttons between chunks)
- "Save Chunks" button → persists to DB

### Page 2: Chunk Annotation (`pages/2_Annotate.py`)
- Left sidebar: document selector + chunk list (showing anchor, first 50 chars, maturity level)
- Main area: selected chunk's full text displayed in a `st.container`
- Below the text: tabbed metadata editor
  - **Tab: Classification** — content archetype (selectbox), domain tags (multiselect from taxonomy), entity references (tag input)
  - **Tab: Legal/Regulatory** — governing regulations (multiselect from regulatory_nodes), risk level, disclaimer text, fair lending flag, PII flag, not-for-customer flag
  - **Tab: Retrieval Engineering** — canonical queries (text_area, one per line), anti-queries (text_area, one per line), context preamble (text_area), embedding text override (text_area), retrieval priority (slider 0.1 to 3.0)
  - **Tab: Relationships** — shows existing edges from/to this chunk. Add new edge: search for target chunk by anchor or text, select relationship type from dropdown, add justification. Delete edge button with confirmation.
  - **Tab: Lifecycle** — annotation maturity (0-4 radio), last validated date, validation cadence
- Save button persists all changes
- Navigation: prev/next chunk buttons for sequential annotation workflow

### Page 3: Relationship Graph (`pages/3_Graph.py`)
- Dropdown to select a document or "All documents"
- NetworkX graph rendered via `streamlit-agraph` or `pyvis`
  - Nodes = chunks (colored by document, sized by maturity level)
  - Edges = relationships (colored by type category: governance=blue, temporal=orange, structural=green, conflict=red, process=purple)
- Click a node → shows chunk details in sidebar
- Click an edge → shows edge metadata in sidebar
- Filter controls: filter by relationship type, by document, by status
- "Orphan Chunks" alert: highlight chunks with zero edges

### Page 4: Regulatory Registry (`pages/4_Regulations.py`)
- CRUD interface for RegulatoryNode entries
- For each regulation: show all chunks governed by it (via edges)
- "Coverage Gaps" view: regulations with no implementing chunks
- Import regulations from a CSV/JSON file

### Page 5: Export (`pages/5_Export.py`)
- Export format selection: JSON, JSONL, Markdown
- Filter: by document, by maturity level minimum, by status, by audience scope
- **THIS IS THE MOST CRITICAL PAGE** — the export must produce self-contained chunk records

### Page 6: Dashboard (`pages/6_Dashboard.py`)
- Total documents, total chunks, total edges
- Annotation maturity distribution (bar chart)
- Chunks needing validation (past their cadence)
- Orphan chunks (no edges)
- Stale chunks (document updated but chunk not re-validated)
- Coverage by domain taxonomy

---

## Export Format (CRITICAL — get this exactly right)

### Each exported chunk must be a self-contained JSON object:

```json
{
  "chunk_id": "uuid",
  "semantic_anchor": "sop-escrow-analysis.annual-review.step-4.exception-a",
  "content_hash": "sha256:...",

  "text": "The actual chunk text content...",
  "embedding_text": "The text that should be embedded. This is the assembled embedding input — see assembly rules below.",

  "document_context": {
    "document_id": "uuid",
    "document_title": "Escrow Analysis Standard Operating Procedure",
    "document_version": "3.1",
    "document_status": "active",
    "effective_date": "2024-01-15",
    "authoring_entity": "Chase Home Lending Servicing Ops",
    "jurisdiction": "federal",
    "audience_scope": "internal-ops",
    "confidence_tier": "authoritative",
    "domain_taxonomy": "Servicing > Escrow > Analysis"
  },

  "chunk_metadata": {
    "section_path": "Annual Review > Step 4 > Exceptions",
    "sequence_order": 17,
    "content_archetype": "exception",
    "domain_tags": ["escrow", "annual-analysis", "timeline-exception"],
    "entity_references": ["MSP System", "Escrow Analysis Team"],
    "annotation_maturity": 3,
    "last_validated": "2024-11-01T00:00:00Z",
    "retrieval_priority": 1.2
  },

  "legal_metadata": {
    "governing_regulations": [
      {
        "citation": "12 CFR § 1024.17(c)(2)",
        "common_name": "RESPA Escrow Account Analysis",
        "regulatory_body": "CFPB",
        "enforcement_risk": "high"
      }
    ],
    "regulatory_risk_level": "high",
    "requires_disclaimer": null,
    "fair_lending_sensitive": false,
    "pii_sensitivity": false,
    "not_for_customer": false,
    "legal_hold": false
  },

  "retrieval_hints": {
    "canonical_queries": [
      "What are the exceptions to the escrow analysis timeline?",
      "When can we delay annual escrow analysis?"
    ],
    "anti_queries": [
      "How to set up a new escrow account",
      "Escrow disbursement schedule"
    ],
    "context_preamble": "The following describes an EXCEPTION to the standard annual escrow analysis timeline. It applies only when the borrower has filed a qualified written request under RESPA Section 6. The standard procedure is described in chunk sop-escrow-analysis.annual-review.step-4.",
    "required_context": ["sop-escrow-analysis.annual-review.step-4"],
    "mutual_exclusion": []
  },

  "relationships": {
    "outgoing": [
      {
        "target_anchor": "sop-escrow-analysis.annual-review.step-4",
        "relationship_type": "exempted_from",
        "strength": "definitive",
        "justification": "This exception modifies the standard Step 4 timeline when a QWR is received",
        "regulatory_basis": "12 CFR § 1024.36",
        "compliance_impact": "blocking",
        "status": "active"
      }
    ],
    "incoming": [
      {
        "source_anchor": "policy-qwr-response.timeline",
        "relationship_type": "triggers",
        "strength": "strong",
        "justification": "Receipt of a QWR triggers this exception process",
        "status": "active"
      }
    ]
  },

  "context_manifest": "CHUNK CONTEXT: This is an EXCEPTION (authoritative) from 'Escrow Analysis Standard Operating Procedure' (active, v3.1). Section: Annual Review > Step 4 > Exceptions. Governed by: RESPA Escrow Account Analysis [12 CFR § 1024.17(c)(2)] (HIGH enforcement risk). RELATIONSHIPS: This chunk is EXEMPTED FROM standard Step 4 timeline; Receipt of QWR TRIGGERS this exception. RETRIEVAL NOTE: Always co-retrieve sop-escrow-analysis.annual-review.step-4."
}
```

### Embedding Text Assembly Rules

The `embedding_text` field is assembled as follows (in this exact order):

```
1. Context preamble (if exists)
2. Document title + " > " + section path
3. Content archetype label + ": " + domain taxonomy
4. "Governed by: " + governing regulation common names (comma-separated)
5. Canonical queries (joined with " | ")
6. "---"
7. Chunk text (or embedding_text_override if set)
```

Example:
```
The following describes an EXCEPTION to the standard annual escrow analysis timeline...
Escrow Analysis Standard Operating Procedure > Annual Review > Step 4 > Exceptions
Exception: Servicing > Escrow > Analysis
Governed by: RESPA Escrow Account Analysis
What are the exceptions to the escrow analysis timeline? | When can we delay annual escrow analysis?
---
When a borrower files a qualified written request under RESPA Section 6 during the...
```

### Context Manifest Assembly Rules

The `context_manifest` field is a single string assembled for injection into LLM context at retrieval time. It is a natural language summary of ALL metadata and relationships. Build it programmatically:

```
CHUNK CONTEXT: This is a {content_archetype} ({confidence_tier}) from '{document_title}' ({status}, v{version}).
Section: {section_path}.
Governed by: {regulation_common_name} [{citation}] ({enforcement_risk} enforcement risk).
RELATIONSHIPS: {for each edge: "This chunk {relationship_description} {target/source anchor};"}.
RETRIEVAL NOTE: {required_context instructions, mutual_exclusion warnings, disclaimer if exists}.
```

---

## File Structure

```
chunkforge/
├── app.py                      # Streamlit entry point, navigation setup
├── pages/
│   ├── 1_Ingest.py             # Document upload and chunking
│   ├── 2_Annotate.py           # Chunk metadata editor
│   ├── 3_Graph.py              # Relationship graph visualization
│   ├── 4_Regulations.py        # Regulatory registry CRUD
│   ├── 5_Export.py             # Export pipeline
│   └── 6_Dashboard.py          # Overview metrics and health
├── core/
│   ├── __init__.py
│   ├── models.py               # SQLAlchemy models (ALL tables defined above)
│   ├── database.py             # DB initialization, session management
│   ├── chunking.py             # Semantic chunking pipeline
│   ├── text_extraction.py      # PDF/DOCX/TXT/MD text extraction
│   ├── export.py               # Export pipeline (JSON, JSONL, MD)
│   ├── graph.py                # NetworkX graph builder, traversal logic
│   └── constants.py            # RELATIONSHIP_TYPES, CONTENT_ARCHETYPES, enums
├── requirements.txt
├── chunkforge.db               # SQLite database (auto-created)
└── README.md
```

---

## Implementation Priorities

Build in this order:
1. `core/models.py` + `core/database.py` — data layer first, always
2. `core/constants.py` — all enums and controlled vocabularies
3. `core/text_extraction.py` — parse uploaded files
4. `core/chunking.py` — semantic chunking with sentence-transformers
5. `pages/1_Ingest.py` — upload + chunk + save workflow
6. `pages/2_Annotate.py` — the chunk annotation editor (most complex page)
7. `core/graph.py` — NetworkX graph operations
8. `pages/3_Graph.py` — graph visualization
9. `core/export.py` — the critical export pipeline
10. `pages/5_Export.py` — export UI
11. `pages/4_Regulations.py` — regulatory registry
12. `pages/6_Dashboard.py` — metrics
13. `app.py` — wire it all together

---

## Dependencies (requirements.txt)

```
streamlit>=1.40.0
sqlalchemy>=2.0
python-docx>=1.1.0
pymupdf>=1.24.0
sentence-transformers>=3.0.0
torch>=2.0
networkx>=3.2
streamlit-agraph>=0.0.45
scikit-learn>=1.4
spacy>=3.7
```

**Note on sentence-transformers**: The `all-MiniLM-L6-v2` model is used for semantic chunking ONLY (computing similarity between paragraphs to find split points). It is NOT used for the final RAG embeddings — that happens downstream. Keep chunking embeddings lightweight.

---

## Key Behaviors and Constraints

### Things to get right:
- **Semantic anchors must be globally unique.** Validate on save. Show clear error if duplicate.
- **Content hash must update when chunk text changes.** This signals re-embedding is needed.
- **Edges reference semantic_anchors, not chunk UUIDs.** This makes edges stable across re-chunking.
- **Export MUST include full relationship context.** Both outgoing and incoming edges, with all edge metadata.
- **Context manifest MUST be auto-generated from metadata.** The admin does not write it manually.
- **Embedding text MUST be assembled from metadata + text.** Not just the raw chunk text.
- **All dropdowns for relationship_type, content_archetype, etc. must use the closed enums.** No free-text for typed fields.
- **Domain taxonomy is free-text but with autocomplete from existing values.** Build a helper that queries distinct taxonomy values already in the DB.

### Things to avoid:
- Do NOT use a graph database. SQLite + NetworkX is sufficient for this scale. Keep it simple.
- Do NOT build authentication. This is a single-admin internal tool.
- Do NOT try to embed chunks in-app. Embedding happens downstream. This tool only PREPARES the embedding text.
- Do NOT over-engineer the UI. Streamlit native components are fine. No custom React components.
- Do NOT use st.session_state excessively. Use it for the current selected document/chunk, not for caching the entire DB.
- Do NOT split the Streamlit pages into more than the 6 listed above.

### Streamlit-specific patterns:
- Use `st.form()` for the annotation editor to avoid re-runs on every widget change
- Use `st.columns()` for side-by-side layouts (e.g., chunk text next to metadata tabs)
- Use `st.tabs()` for the metadata categories in the annotation page
- Use `@st.cache_resource` for the database session
- Use `@st.cache_data` with TTL for expensive queries (chunk counts, graph metrics)
- Use `st.rerun()` after save operations to refresh the UI state

---

## Domain Taxonomy Conventions

Use `>` as a hierarchy separator. Pre-seed with these top-level categories (but allow the admin to create new ones):

```
Servicing > Escrow > Analysis
Servicing > Escrow > Disbursement
Servicing > Escrow > Surplus/Shortage
Servicing > Payment Processing
Servicing > Loss Mitigation
Servicing > Payoff
Servicing > Transfers
Origination > Underwriting
Origination > Disclosure
Origination > Closing
Compliance > RESPA
Compliance > TILA
Compliance > ECOA
Compliance > Fair Lending
Compliance > State Regulations
Customer Communication > Scripts
Customer Communication > Letters
Customer Communication > Dispute Response
```

---

## Testing Guidance

When testing, use this mental model:
1. Upload a 2-3 page SOP document
2. Chunk it (should produce 5-15 chunks depending on content)
3. Annotate 3 chunks with different archetypes and at least 2 edges between them
4. Add a regulatory node and link it to a chunk via a `governed_by` edge
5. Export and verify:
   - Every exported chunk has its full `document_context`
   - Every exported chunk has its `relationships` populated (both directions)
   - The `embedding_text` includes the context preamble and metadata
   - The `context_manifest` accurately describes the chunk's position and relationships
   - A chunk with `required_context` references produces valid anchor references in the export

If any of these verification steps fail, the export pipeline is broken and must be fixed before anything else.
