import streamlit as st
import uuid
from chunkforge.core.database import db_session
from chunkforge.core.models import RegulatoryNode
from chunkforge.core.constants import ENFORCEMENT_RISK_LEVELS

st.title("Regulatory Registry")
st.markdown("Manage governing regulations and legal citations.")

# Form inside a container
st.subheader("Register New Authority")
with st.container(border=True):
    with st.form("new_reg_form", border=False):
        col1, col2 = st.columns(2)
        with col1:
            citation = st.text_input("Citation Handle", placeholder="e.g. 12 CFR § 1024.17(c)")
            common_name = st.text_input("Common Alias", placeholder="e.g. RESPA Section 17")
        with col2:
            reg_body = st.selectbox("Authority Body", options=["CFPB", "OCC", "HUD", "State Authority", "Oversight Board"])
            risk = st.selectbox("Enforcement Risk Profile", options=ENFORCEMENT_RISK_LEVELS)
        
        if st.form_submit_button("Create Regulatory Node", type="primary"):
            if citation:
                new_reg = RegulatoryNode(
                    id=str(uuid.uuid4()),
                    citation=citation,
                    common_name=common_name,
                    regulatory_body=reg_body,
                    enforcement_risk=risk
                )
                db_session.add(new_reg)
                db_session.commit()
                st.toast(f"Node '{citation}' registered.")
                st.rerun()

st.divider()

# List with better cards
st.subheader("Active Registry")
regs = db_session.query(RegulatoryNode).all()
if not regs:
    st.info("Registry is empty.")
else:
    for reg in regs:
        with st.expander(f"{reg.citation} — {reg.common_name or 'No Alias'}"):
            c1, c2, c3 = st.columns([2, 2, 1])
            with c1:
                st.markdown(f"**Regulatory Body:** {reg.regulatory_body}")
            with c2:
                st.markdown(f"**Risk Level:** `{reg.enforcement_risk.upper()}`")
            with c3:
                if st.button("Revoke", key=f"del_{reg.id}", type="secondary"):
                    db_session.delete(reg)
                    db_session.commit()
                    st.rerun()
