# Relationship Types and their definitions
RELATIONSHIP_TYPES = {
    # Governance
    "governed_by": "The source chunk must comply with the rules or regulations defined in the target. Use for policy-to-regulation links.",
    "implements": "The source is a concrete action, form, or step that fulfills a requirement in the target policy.",
    "constrained_by": "The source's scope or execution is limited by specific conditions mentioned in the target.",
    "exempted_from": "The source explicitly describes a scenario where the target rule does NOT apply.",

    # Temporal
    "supersedes": "The source is the current version and the target is obsolete. Documentation history link.",
    "amends": "The source makes partial changes to the target without replacing it entirely.",
    "effective_after": "The source rule only becomes active once the target condition or date has been met.",

    # Structural
    "elaborates": "The source provides more granular detail, examples, or sub-steps for the higher-level target.",
    "summarizes": "The source provides a high-level overview or abstraction of the detailed target content.",
    "prerequisite_for": "The source must be understood or completed before the target can be effectively utilized.",
    "alternative_to": "The source represents a different path or logic to achieve the same goal as the target.",

    # Conflict
    "contradicts": "A direct logical or legal conflict exists between the source and target. Requires resolution.",
    "tension_with": "The source and target are not directly contradictory but create ambiguity when read together.",
    "resolves": "The source provides the final ruling that settles a contradiction involving the target.",

    # Process
    "triggers": "The completion of the logic in the source initiates the workflow described in the target.",
    "feeds_into": "The informational output of the source is required as an input for the target.",
    "escalates_to": "If the source condition results in an exception or failure, the process moves to the target.",
    "parallel_with": "The source and target can or should be executed concurrently within the same workflow.",
}

# Content Archetypes and their definitions
CONTENT_ARCHETYPES = {
    "definition": "Official meaning of a term, acronym, or concept used within the documentation.",
    "procedure": "Step-by-step instructions for completing a specific task or workflow phase.",
    "policy": "High-level governing principles, rules of conduct, or mandatory requirements.",
    "criteria": "Specific conditions or standards used to make a determination or decision.",
    "exception": "Scenarios or conditions that deviate from the standard policy or procedure.",
    "example": "Illustrative cases or scenarios that clarify a rule or step through application.",
    "calculation": "Mathematical formulas, logic-based values, or computational steps.",
    "reference": "Links to external systems, forms, or other foundational documents.",
    "guidance": "Advisory information that is recommended but not strictly mandatory.",
    "script": "Verbatim text meant to be read to customers or used in external communications."
}

# Confidence Tiers and their definitions
CONFIDENCE_TIERS = {
    "authoritative": "Primary source of truth; legally binding or approved by executive leadership.",
    "interpretive": "Expert analysis or legal counsel clarification on a primary source.",
    "operational": "Standard business practice; how the work is actually performed today.",
    "informal": "Peer-to-peer knowledge, tribal knowledge, or unverified draft content."
}

# Audience Scopes and their definitions
AUDIENCE_SCOPES = {
    "internal-ops": "Execution teams, loan officers, and standard operational staff.",
    "customer-facing-agent": "Contact center staff and agents directly interacting with clients.",
    "compliance-team": "Legal, Audit, and Regulatory Oversight departments.",
    "customer-direct": "Content safe for direct display to customers or public consumption."
}

# Document Statuses
DOCUMENT_STATUSES = {
    "draft": "Initial creation phase; not yet approved for production use.",
    "active": "Current version in force; the standard for present operations.",
    "superseded": "Historical version; replaced by a newer update but kept for context.",
    "archived": "Obsolete content removed from standard operations."
}

# Compliance Impact Levels
COMPLIANCE_IMPACT_LEVELS = {
    "blocking": "Failure to follow results in immediate legal/regulatory violation.",
    "material": "Significant risk if ignored; requires specific reporting or oversight.",
    "informational": "Best practice for compliance; low direct regulatory risk."
}

# Enforcement Risk Levels
ENFORCEMENT_RISK_LEVELS = {
    "high": "Subject to frequent audit and significant financial penalties.",
    "medium": "Periodic review required; moderate operational risk.",
    "low": "Standard oversight; minimal risk of external enforcement action."
}
