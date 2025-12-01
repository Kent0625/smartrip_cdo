import streamlit as st
import os
import pandas as pd
from dotenv import load_dotenv
from rag_pipeline import SmartTripRAG
from PIL import Image
import base64

load_dotenv()

# Page Config
st.set_page_config(
    page_title="SmartTrip CDO",
    page_icon="🌴",
    layout="wide",
    initial_sidebar_state="expanded"
)

# === CUSTOM CSS & ASSETS ===

def get_base64_logo(file_path):
    with open(file_path, "rb") as f:
        data = f.read()
    return base64.b64encode(data).decode()

# Load Logo (if exists)
current_dir = os.path.dirname(os.path.abspath(__file__))
# Try final_logo.svg first, then logo.png
logo_path = os.path.join(current_dir, "assets", "final_logo.svg")
if not os.path.exists(logo_path):
    logo_path = os.path.join(current_dir, "assets", "logo.png")

if not os.path.exists(logo_path):
    # Fallback if running from root
    if os.path.exists("src/assets/final_logo.svg"):
        logo_path = "src/assets/final_logo.svg"
    else:
        logo_path = "src/assets/logo.png"

st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'Poppins', sans-serif;
        color: #333;
    }
    
    /* Main container */
    .main {
        background-color: #f9fafb;
    }

    /* Header Styling */
    h1 {
        color: #003366; /* Primary Blue */
        font-weight: 600;
    }
    
    /* Button Styling */
    .stButton>button {
        width: 100%;
        background-color: #CC0000; /* Secondary Red */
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
        background-color: #ffffff;
        border-right: 1px solid #e5e7eb;
    }
    
    /* Message Bubbles */
    .user-message {
        background-color: #e0e7ff;
        padding: 15px;
        border-radius: 15px 15px 0 15px;
        margin-bottom: 10px;
        color: #333;
    }
    .assistant-message {
        background-color: #ffffff;
        padding: 15px;
        border-radius: 15px 15px 15px 0;
        margin-bottom: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        border: 1px solid #f3f4f6;
    }
    
    /* Info Box */
    .stAlert {
        border-radius: 10px;
        border: none;
        background-color: #eff6ff;
        color: #1e3a8a;
    }
    
    </style>
    """, unsafe_allow_html=True)

# === SIDEBAR ===
with st.sidebar:
    # Logo Display
    if os.path.exists(logo_path):
        if logo_path.endswith(".svg"):
            try:
                b64_logo = get_base64_logo(logo_path)
                st.markdown(f'<img src="data:image/svg+xml;base64,{b64_logo}" style="width: 100%; max-width: 300px;">', unsafe_allow_html=True)
            except Exception as e:
                st.error(f"Error loading logo: {e}")
        else:
            st.image(logo_path, use_column_width=True)
    else:
        st.title("SmartTrip CDO")
    
    st.markdown("### ⚙️ Configuration")
    
    env_api_key = os.getenv("GEMINI_API_KEY", "")
    api_key = st.text_input("Gemini API Key", value=env_api_key, type="password", help="Enter your Google Gemini API Key")
    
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
    if os.path.exists(logo_path):
        if logo_path.endswith(".svg"):
            try:
                b64_logo = get_base64_logo(logo_path)
                st.markdown(f'<img src="data:image/svg+xml;base64,{b64_logo}" width="80">', unsafe_allow_html=True)
            except:
                st.image(logo_path, width=80)
        else:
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
        st.warning("⚠️ Please enter your Gemini API Key in the sidebar to start planning.")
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
