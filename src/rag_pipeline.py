import pandas as pd
import google.generativeai as genai
import json
import os
from prompts import EXTRACTION_PROMPT, GENERATION_PROMPT

class SmartTripRAG:
    def __init__(self, api_key, csv_path):
        self.api_key = api_key
        self.csv_path = csv_path
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')
        self.df = pd.read_csv(self.csv_path)
        
        # Data Cleaning
        # Remove empty rows if any (the file seems to have many commas at the end)
        self.df = self.df.dropna(subset=['name'])
        
        # Clean price columns: remove '?' and other non-numeric chars, convert to float
        def clean_price(price_str):
            if pd.isna(price_str):
                return 0.0
            # Remove non-numeric characters except decimal point
            clean_str = ''.join(c for c in str(price_str) if c.isdigit() or c == '.')
            return float(clean_str) if clean_str else 0.0

        self.df['min_price'] = self.df['Minimum Price Estimate'].apply(clean_price)
        self.df['max_price'] = self.df['Maximum Price Estimate'].apply(clean_price)

    def stage1_extract_constraints(self, user_query):
        # === GENAI COMPONENT: INTENT EXTRACTION ===
        # Use JSON mode for reliability
        try:
            response = self.model.generate_content(
                f"{EXTRACTION_PROMPT}\nUser Input: {user_query}",
                generation_config=genai.GenerationConfig(response_mime_type="application/json")
            )
            constraints = json.loads(response.text)
            
            # Apply defaults if keys are missing or None
            if not constraints.get("budget"): constraints["budget"] = 5000
            if not constraints.get("duration"): constraints["duration"] = 8
            if constraints.get("interests") is None: constraints["interests"] = []
            if not constraints.get("group_type"): constraints["group_type"] = "solo"
            
            return constraints
        except Exception as e:
            print(f"Error parsing JSON: {e}")
            return {"budget": 5000, "duration": 8, "interests": [], "group_type": "solo"}

    def stage2_deterministic_filtering(self, constraints):
        # === DETERMINISTIC COMPONENT: PANDAS FILTERING (SAFETY LAYER) ===
        budget = constraints.get("budget", 5000)
        interests = constraints.get("interests", [])
        
        # Filter by budget: Use min_price as the threshold
        # We keep attractions where the minimum price is within the budget
        filtered_df = self.df[self.df['min_price'] <= budget].copy()
        
        # Filter by interests if specified
        if interests:
            # Case-insensitive partial match across multiple columns
            pattern = '|'.join(interests)
            
            # Check category and best_for columns
            mask = (
                filtered_df['category'].str.contains(pattern, case=False, na=False) | 
                filtered_df['best_for'].str.contains(pattern, case=False, na=False) |
                filtered_df['description'].str.contains(pattern, case=False, na=False)
            )
            filtered_df = filtered_df[mask]
        
        # If filtering removes everything, fall back to budget only
        if filtered_df.empty:
            filtered_df = self.df[self.df['min_price'] <= budget].copy()
            
        return filtered_df

    def stage3_generate_itinerary(self, constraints, filtered_df):
        # === GENAI COMPONENT: GROUNDED GENERATION ===
        attractions_list = filtered_df.to_dict(orient='records')
        
        prompt = GENERATION_PROMPT.format(
            attractions_list=json.dumps(attractions_list, indent=2),
            user_constraints=json.dumps(constraints, indent=2)
        )
        
        response = self.model.generate_content(prompt)
        return response.text
