from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, Boolean, Text, DateTime, Date, ForeignKey, JSON
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()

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
