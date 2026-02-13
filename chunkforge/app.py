import streamlit as st
import sys
import os

# Add parent directory to sys.path to allow importing 'chunkforge' as a package
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from chunkforge.core.database import init_db

# Page config
st.set_page_config(
    page_title="ChunkForge Admin",
    page_icon="⚒️", # Keeping small icon for tab, but removing from UI
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for Professional Aesthetics
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');

    html, body, [class*="st-"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background-color: #F8F9FA;
    }

    h1, h2, h3 {
        color: #004A99;
        font-weight: 700 !important;
    }

    .stButton>button {
        background-color: #005EB8;
        color: white;
        border-radius: 4px;
        border: none;
        padding: 0.5rem 1rem;
        font-weight: 600;
        transition: all 0.2s ease;
    }

    .stButton>button:hover {
        background-color: #004A99;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }

    .stExpander {
        border: 1px solid #E9ECEF !important;
        border-radius: 8px !important;
        background-color: white !important;
    }

    .stSidebar {
        background-color: #FFFFFF !important;
        border-right: 1px solid #E9ECEF;
    }

    section[data-testid="stSidebarNav"] {
        padding-top: 2rem;
    }
    
    /* Remove emojis from navigation if they are passed as strings */
    </style>
""", unsafe_allow_html=True)

# Initialize database
init_db()

# Navigation - Emojis removed for professional look
pg = st.navigation([
    st.Page("pages/1_Ingest.py", title="Document Ingestion"),
    st.Page("pages/2_Annotate.py", title="Chunk Annotation"),
    st.Page("pages/3_Graph.py", title="Relationship Graph"),
    st.Page("pages/4_Regulations.py", title="Regulatory Registry"),
    st.Page("pages/5_Export.py", title="Export Pipeline"),
    st.Page("pages/6_Dashboard.py", title="Analytics Dashboard"),
])

st.sidebar.title("ChunkForge")
st.sidebar.markdown("---")

pg.run()
