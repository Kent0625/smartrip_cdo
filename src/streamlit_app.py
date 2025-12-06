import streamlit as st
import os
import pandas as pd
from dotenv import load_dotenv
from rag_pipeline import SmartTripRAG
from PIL import Image

load_dotenv()

# Page Config
st.set_page_config(
    page_title="SmartTrip CDO",
    page_icon="🌴",
    layout="wide",
    initial_sidebar_state="expanded"
)

# === CUSTOM CSS & ASSETS ===

# Load Logo
current_dir = os.path.dirname(os.path.abspath(__file__))
possible_logo_paths = [
    os.path.join(current_dir, "logo.png"),  # Absolute path if streamlit_app.py is in src/
    "src/logo.png",                          # Relative path from project root
]

logo_path = None
for path in possible_logo_paths:
    if os.path.exists(path):
        logo_path = path
        break

st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'Poppins', sans-serif;
    }
    
    /* Main container */
    .main {
        /* background-color managed by Streamlit theme */
    }

    /* Header Styling */
    h1 {
        /* color managed by Streamlit theme */
        font-weight: 600;
    }
    
    /* Button Styling */
    .stButton>button {
        width: 100%;
        /* Secondary Red - keeping as brand color, usually visible on dark/light */
        background-color: #CC0000; 
        color: white;
        border: none;
        padding: 10px 20px;
        border-radius: 12px;
        font-weight: 500;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        background-color: #990000;
        transform: translateY(-2px);
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    /* Chat Input Styling */
    .stTextInput>div>div>input {
        border-radius: 25px;
        border: 1px solid #e5e7eb;
        padding: 10px 20px;
    }
    
    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        /* background-color managed by Streamlit theme */
        border-right: 1px solid #e5e7eb;
    }

    /* Logo visibility fix for dark mode (white background PNG) */
    section[data-testid="stSidebar"] > div > div > img,
    div[data-testid="stImage"] > img {
        background-color: rgba(255, 255, 255, 0.95) !important; /* Stronger white background */
        padding: 10px !important;
        border-radius: 8px !important;
    }


    /* Message Bubbles */
    .user-message {
        background-color: #e0e7ff; /* Keeping light blue for distinction */
        padding: 15px;
        border-radius: 15px 15px 0 15px;
        margin-bottom: 10px;
        color: #1f2937; /* Dark gray text ensures readability on light blue bg in both modes */
    }
    .assistant-message {
        background-color: var(--secondary-background-color);
        padding: 15px;
        border-radius: 15px 15px 15px 0;
        margin-bottom: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        border: 1px solid #f3f4f6;
        color: var(--text-color);
    }
    
    /* Info Box */
    .stAlert {
        border-radius: 10px;
        border: none;
        /* background/color managed by Streamlit for st.info/st.warning/etc */
    }
    </style>
    """, unsafe_allow_html=True)

# === SIDEBAR ===
with st.sidebar:
    # Logo Display
    if logo_path:
        st.image(logo_path, use_column_width=True)
    else:
        st.title("SmartTrip CDO")
    
    st.markdown("### ⚙️ Configuration")
    
    # API Key Handling (Secrets/Env)
    try:
        if "GEMINI_API_KEY" in st.secrets:
            api_key = st.secrets["GEMINI_API_KEY"]
        else:
            api_key = os.getenv("GEMINI_API_KEY", "")
    except FileNotFoundError:
        # Fallback for environments without secrets.toml (like Hugging Face Spaces)
        api_key = os.getenv("GEMINI_API_KEY", "")

    if not api_key:
        st.error("Missing GEMINI_API_KEY. Please set it in .streamlit/secrets.toml (local) or Space Settings (cloud).")
    
    st.divider()
    
    debug_mode = st.toggle("Debug Mode", value=False)
    
    st.markdown("### ℹ️ About")
    st.info(
        "**SmartTrip CDO** creates personalized "
        "Cagayan de Oro itineraries using AI + curated local data."
    )
    
    if st.button("Clear Chat History", type="secondary"):
        st.session_state.messages = []
        st.rerun()

# === MAIN CONTENT ===

# Header Area
col1, col2 = st.columns([1, 5])
with col1:
    if logo_path:
        st.image(logo_path, width=80)
with col2:
    st.title("SmartTrip CDO")
    st.markdown("*Your Intelligent Travel Companion for the City of Golden Friendship*")

st.divider()

# Initialize Session State
if "messages" not in st.session_state:
    st.session_state.messages = []
    # Add an initial greeting if empty
    st.session_state.messages.append({
        "role": "assistant", 
        "content": "Maayong buntag! 👋 I'm your local CDO guide. Tell me your budget, interests, and how much time you have, and I'll plan your perfect trip!"
    })

# Display Chat History
for message in st.session_state.messages:
    role = message["role"]
    with st.chat_message(role):
        st.markdown(message["content"])

# Input Area
user_query = st.chat_input("e.g., 'I have 5000 pesos, love nature, and have 8 hours'")

if user_query:
    if not api_key:
        st.warning("⚠️ API Key missing. Please configure secrets.toml.")
    else:
        # Add user message
        st.session_state.messages.append({"role": "user", "content": user_query})
        with st.chat_message("user"):
            st.markdown(user_query)
        
        with st.chat_message("assistant"):
            with st.spinner("🗺️ Crafting your itinerary..."):
                try:
                    # Initialize RAG
                    current_dir = os.path.dirname(os.path.abspath(__file__))
                    possible_paths = [
                        os.path.join(current_dir, '..', 'cdo_attractions_revised2.1.csv'),
                        os.path.join(current_dir, 'cdo_attractions_revised2.1.csv'),
                        os.path.join(os.getcwd(), 'cdo_attractions_revised2.1.csv')
                    ]
                    
                    csv_path = None
                    for path in possible_paths:
                        if os.path.exists(path):
                            csv_path = path
                            break
                    
                    if not csv_path:
                        st.error("❌ Database file not found. Please contact support.")
                        st.stop()

                    rag = SmartTripRAG(api_key=api_key, csv_path=csv_path)
                    
                    # RAG Pipeline
                    constraints = rag.stage1_extract_constraints(user_query)
                    filtered_df = rag.stage2_deterministic_filtering(constraints)
                    
                    if filtered_df.empty:
                        response_text = "I couldn't find any attractions matching your specific criteria. Try adjusting your budget or interests!"
                    else:
                        response_text = rag.stage3_generate_itinerary(constraints, filtered_df)
                    
                    st.markdown(response_text)
                    st.session_state.messages.append({"role": "assistant", "content": response_text})
                    
                    # Debug Info
                    if debug_mode:
                        with st.expander("🔍 Backend Logic", expanded=False):
                            st.caption("Extracted Constraints")
                            st.json(constraints)
                            st.caption(f"Filtered Database ({len(filtered_df)} matches)")
                            st.dataframe(filtered_df[['name', 'category', 'min_price', 'location_cluster']])
                            
                except Exception as e:
                    st.error(f"An error occurred: {str(e)}")
