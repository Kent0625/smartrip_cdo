import streamlit as st
import pandas as pd
import os
from rag_pipeline import SmartTripRAG

# Page Config
st.set_page_config(
    page_title="SmartTrip CDO",
    page_icon="🌴",
    layout="wide"
)

# Title and Header
st.title("🌴 SmartTrip CDO: AI Travel Planner")
st.markdown("""
Welcome to **SmartTrip CDO**, your intelligent travel companion for Cagayan de Oro!
Enter your travel preferences below, and our AI will generate a personalized itinerary for you.
""")

# Sidebar for API Key and Debugging
with st.sidebar:
    st.header("Settings")
    
    # Try to get API key from secrets, env, or input
    api_key = None
    try:
        api_key = st.secrets.get("GOOGLE_API_KEY")
    except Exception:
        pass
        
    if not api_key:
        api_key = os.getenv("GOOGLE_API_KEY")
        
    if not api_key:
        api_key = st.text_input("Enter Google Gemini API Key", type="password")
        if not api_key:
            st.warning("Please enter your API Key to proceed.")
            st.stop()
    
    st.success("API Key Loaded!")
    
    st.divider()
    show_debug = st.checkbox("Show Debug Info (Pipeline Stages)")

# Main Interface
user_query = st.text_area(
    "Describe your ideal trip:",
    placeholder="I want a 2-day adventure trip with my friends. We have a budget of 3000 pesos each and love nature.",
    height=100
)

if st.button("Generate Itinerary", type="primary"):
    if not user_query:
        st.error("Please enter a trip description.")
    else:
        with st.spinner("Planning your perfect trip..."):
            try:
                # Initialize Pipeline
                rag = SmartTripRAG(api_key=api_key)
                
                # Run Pipeline
                results = rag.run_pipeline(user_query)
                
                # Display Results
                st.subheader("✨ Your Personalized Itinerary")
                st.markdown(results["itinerary"])
                
                # Debug / Explanation Section
                if show_debug:
                    st.divider()
                    st.subheader("🔧 System Internals (Debug View)")
                    
                    c1, c2 = st.columns(2)
                    
                    with c1:
                        st.markdown("**Stage 1: Extracted Constraints (JSON)**")
                        st.json(results["constraints"])
                    
                    with c2:
                        st.markdown("**Stage 2: Filtered Attractions (Deterministic)**")
                        st.dataframe(results["filtered_data"][["name", "category", "parsed_cost", "rating"]])
                        st.caption(f"Found {len(results['filtered_data'])} matching attractions.")
                        
            except Exception as e:
                st.error(f"An error occurred: {e}")

# Footer
st.divider()
st.markdown("SmartTrip CDO Research Project | Powered by Gemini 1.5 Flash")