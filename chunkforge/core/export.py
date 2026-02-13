import json
from chunkforge.core.database import db_session
from chunkforge.core.models import Chunk, Document, Edge, RegulatoryNode

def assemble_embedding_text(chunk, doc):
    """
    Assembles embedding text according to specification:
    1. Context preamble (if exists)
    2. Document title + " > " + section path
    3. Content archetype label + ": " + domain taxonomy
    4. "Governed by: " + governing regulation common names (comma-separated)
    5. Canonical queries (joined with " | ")
    6. "---"
    7. Chunk text (or embedding_text_override if set)
    """
    lines = []
    if chunk.context_preamble:
        lines.append(chunk.context_preamble)
    
    lines.append(f"{doc.title} > {chunk.section_path or 'Root'}")
    lines.append(f"{chunk.content_archetype or 'Info'}: {doc.domain_taxonomy or 'Unclassified'}")
    
    # Get regulation common names
    reg_names = []
    if chunk.governing_regulations:
        for citation in chunk.governing_regulations:
            reg = db_session.query(RegulatoryNode).filter_by(citation=citation).first()
            if reg:
                reg_names.append(reg.common_name or citation)
    
    if reg_names:
        lines.append(f"Governed by: {', '.join(reg_names)}")
    
    if chunk.canonical_queries:
        lines.append(" | ".join(chunk.canonical_queries))
    
    lines.append("---")
    lines.append(chunk.embedding_text_override or chunk.text)
    
    return "\n".join(lines)

def assemble_context_manifest(chunk, doc, outgoing_edges, incoming_edges):
    """
    Assembles context manifest according to specification:
    CHUNK CONTEXT: This is a {content_archetype} ({confidence_tier}) from '{document_title}' ({status}, v{version}).
    Section: {section_path}.
    Governed by: {regulation_common_name} [{citation}] ({enforcement_risk} enforcement risk).
    RELATIONSHIPS: {for each edge: "This chunk {relationship_description} {target/source anchor};"}.
    RETRIEVAL NOTE: {required_context instructions, mutual_exclusion warnings, disclaimer if exists}.
    """
    manifest = f"CHUNK CONTEXT: This is a {chunk.content_archetype or 'chunk'} ({doc.confidence_tier or 'operational'}) from '{doc.title}' ({doc.status or 'active'}, v{doc.version or '1.0'}).\n"
    manifest += f"Section: {chunk.section_path or 'Root'}.\n"
    
    # Regulatory info
    if chunk.governing_regulations:
        reg_parts = []
        for citation in chunk.governing_regulations:
            reg = db_session.query(RegulatoryNode).filter_by(citation=citation).first()
            if reg:
                reg_parts.append(f"{reg.common_name or 'Regulation'} [{reg.citation}] ({reg.enforcement_risk or 'medium'} enforcement risk)")
        if reg_parts:
            manifest += f"Governed by: {'; '.join(reg_parts)}.\n"
    
    # Relationships
    rel_parts = []
    for edge in outgoing_edges:
        rel_parts.append(f"This chunk {edge.relationship_type.replace('_', ' ')} `{edge.target_anchor}`")
    for edge in incoming_edges:
        rel_parts.append(f"`{edge.source_anchor}` {edge.relationship_type.replace('_', ' ')} this chunk")
    
    if rel_parts:
        manifest += f"RELATIONSHIPS: {'; '.join(rel_parts)}.\n"
    
    # Retrieval Notes
    notes = []
    if chunk.required_context:
        notes.append(f"Always co-retrieve {', '.join(chunk.required_context)}")
    if chunk.mutual_exclusion:
        notes.append(f"Do NOT retrieve with {', '.join(chunk.mutual_exclusion)}")
    if chunk.requires_disclaimer:
        notes.append(f"DISCLAIMER: {chunk.requires_disclaimer}")
    
    if notes:
        manifest += f"RETRIEVAL NOTE: {'. '.join(notes)}."
        
    return manifest

def export_chunk_to_json(chunk_id):
    """Exports a single chunk to the self-contained JSON format."""
    chunk = db_session.get(Chunk, chunk_id)
    doc = chunk.document
    
    outgoing = db_session.query(Edge).filter_by(source_anchor=chunk.semantic_anchor).all()
    incoming = db_session.query(Edge).filter_by(target_anchor=chunk.semantic_anchor).all()
    
    # Build relationships block
    relationships = {
        "outgoing": [
            {
                "target_anchor": e.target_anchor,
                "relationship_type": e.relationship_type,
                "strength": e.strength,
                "justification": e.justification,
                "regulatory_basis": e.regulatory_basis,
                "compliance_impact": e.compliance_impact,
                "status": e.status
            } for e in outgoing
        ],
        "incoming": [
            {
                "source_anchor": e.source_anchor,
                "relationship_type": e.relationship_type,
                "strength": e.strength,
                "justification": e.justification,
                "status": e.status
            } for e in incoming
        ]
    }
    
    # Resolve regulatory nodes for JSON
    reg_nodes = []
    if chunk.governing_regulations:
        for citation in chunk.governing_regulations:
            reg = db_session.query(RegulatoryNode).filter_by(citation=citation).first()
            if reg:
                reg_nodes.append({
                    "citation": reg.citation,
                    "common_name": reg.common_name,
                    "regulatory_body": reg.regulatory_body,
                    "enforcement_risk": reg.enforcement_risk
                })

    return {
        "chunk_id": chunk.id,
        "semantic_anchor": chunk.semantic_anchor,
        "content_hash": chunk.content_hash,
        "text": chunk.text,
        "embedding_text": assemble_embedding_text(chunk, doc),
        "document_context": {
            "document_id": doc.id,
            "document_title": doc.title,
            "document_version": doc.version,
            "document_status": doc.status,
            "effective_date": str(doc.effective_date) if doc.effective_date else None,
            "authoring_entity": doc.authoring_entity,
            "jurisdiction": doc.jurisdiction,
            "audience_scope": doc.audience_scope,
            "confidence_tier": doc.confidence_tier,
            "domain_taxonomy": doc.domain_taxonomy
        },
        "chunk_metadata": {
            "section_path": chunk.section_path,
            "sequence_order": chunk.sequence_order,
            "content_archetype": chunk.content_archetype,
            "domain_tags": chunk.domain_tags,
            "entity_references": chunk.entity_references,
            "annotation_maturity": chunk.annotation_maturity,
            "last_validated": str(chunk.last_validated) if chunk.last_validated else None,
            "retrieval_priority": chunk.retrieval_priority
        },
        "legal_metadata": {
            "governing_regulations": reg_nodes,
            "regulatory_risk_level": chunk.regulatory_risk_level,
            "requires_disclaimer": chunk.requires_disclaimer,
            "fair_lending_sensitive": chunk.fair_lending_sensitive,
            "pii_sensitivity": chunk.pii_sensitivity,
            "not_for_customer": chunk.not_for_customer,
            "legal_hold": chunk.legal_hold
        },
        "retrieval_hints": {
            "canonical_queries": chunk.canonical_queries,
            "anti_queries": chunk.anti_queries,
            "context_preamble": chunk.context_preamble,
            "required_context": chunk.required_context,
            "mutual_exclusion": chunk.mutual_exclusion
        },
        "relationships": relationships,
        "context_manifest": assemble_context_manifest(chunk, doc, outgoing, incoming)
    }

def export_document_to_jsonl(doc_id):
    """Exports all chunks of a document to JSONL string."""
    chunks = db_session.query(Chunk).filter_by(document_id=doc_id).order_by(Chunk.sequence_order).all()
    lines = []
    for c in chunks:
        lines.append(json.dumps(export_chunk_to_json(c.id)))
    return "\n".join(lines)
