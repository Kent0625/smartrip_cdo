import streamlit as st
import os
import pandas as pd
from dotenv import load_dotenv
from rag_pipeline import SmartTripRAG

load_dotenv()

# Page Config
st.set_page_config(
    page_title="SmartTrip CDO",
    page_icon="🌴",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for aesthetics
st.markdown("""
    <style>
    .main {
        background-color: #f8f9fa;
    }
    .stButton>button {
        width: 100%;
        background-color: #ff4b4b;
        color: white;
        border-radius: 10px;
    }
    .stTextInput>div>div>input {
        border-radius: 10px;
    }
    h1 {
        color: #ff4b4b;
        font-family: 'Helvetica Neue', sans-serif;
    }
    h2, h3 {
        color: #333;
    }
    .stChatInputContainer {
        padding-bottom: 20px;
    }
    </style>
    """, unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.title("⚙️ Configuration")
    
    # Check for env var for easier testing
    env_api_key = os.getenv("GEMINI_API_KEY", "")
    api_key = st.text_input("Gemini API Key", value=env_api_key, type="password", help="Enter your Google Gemini API Key")
    
    st.divider()
    
    debug_mode = st.toggle("Debug Mode", value=False, help="Show intermediate RAG steps")
    
    st.markdown("---")
    st.markdown("### About")
    st.info(
        "SmartTrip CDO is a Static RAG system that generates personalized "
        "travel itineraries for Cagayan de Oro City."
    )
    
    if st.button("Clear Chat History", type="primary"):
        st.session_state.messages = []
        st.rerun()

# Main Content
st.title("🌴 SmartTrip CDO: AI Travel Planner")
st.markdown("Welcome to your personalized travel assistant for Cagayan de Oro! Tell us what you're looking for.")

# Initialize Session State
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display Chat History
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        # If this message has debug info attached (stored in a separate way? or just appended)
        # For simplicity, we'll show debug info immediately after the response in the loop if we stored it,
        # but here we just render the text. Debug info is transient for the current turn usually.

# Input
user_query = st.chat_input("Describe your ideal trip (e.g., 'I have 5000 pesos and want to see nature spots for 8 hours')")

if user_query:
    if not api_key:
        st.error("Please enter your Gemini API Key in the sidebar to proceed.")
    else:
        # Add user message to chat
        st.session_state.messages.append({"role": "user", "content": user_query})
        with st.chat_message("user"):
            st.markdown(user_query)
        
        with st.chat_message("assistant"):
            with st.spinner("Planning your adventure..."):
                try:
                    # Initialize RAG
                    # Determine path to CSV
                    current_dir = os.path.dirname(os.path.abspath(__file__))
                    possible_paths = [
                        os.path.join(current_dir, '..', 'cdo_attractions_revised2.1.csv'), # From src/../
                        os.path.join(current_dir, 'cdo_attractions_revised2.1.csv'),       # In src/
                        os.path.join(os.getcwd(), 'cdo_attractions_revised2.1.csv')        # In CWD
                    ]
                    
                    csv_path = None
                    for path in possible_paths:
                        if os.path.exists(path):
                            csv_path = path
                            break
                    
                    # Verify CSV exists
                    if not csv_path:
                        st.error(f"Database file not found. Searched in: {possible_paths}")
                        st.stop()

                    rag = SmartTripRAG(api_key=api_key, csv_path=csv_path)
                    
                    # Stage 1: Extraction
                    constraints = rag.stage1_extract_constraints(user_query)
                    
                    # Stage 2: Filtering
                    filtered_df = rag.stage2_deterministic_filtering(constraints)
                    
                    # Stage 3: Generation
                    itinerary = rag.stage3_generate_itinerary(constraints, filtered_df)
                    
                    st.markdown(itinerary)
                    st.session_state.messages.append({"role": "assistant", "content": itinerary})
                    
                    # Debug Info (Only shows for the latest query)
                    if debug_mode:
                        with st.expander("🔍 Debug Information", expanded=True):
                            st.subheader("Stage 1: Extracted Constraints")
                            st.json(constraints)
                            
                            st.subheader(f"Stage 2: Filtered Attractions ({len(filtered_df)} found)")
                            st.dataframe(filtered_df[['name', 'category', 'min_price', 'location_cluster']])
                            
                except Exception as e:
                    st.error(f"An error occurred: {str(e)}")

