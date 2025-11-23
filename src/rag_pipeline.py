import json
import pandas as pd
import google.generativeai as genai
from prompts import EXTRACTION_PROMPT, GENERATION_PROMPT

class SmartTripRAG:
    def __init__(self, api_key, data_path="cdo_attractions_revised2.1.csv"):
        self.data_path = data_path
        self.df = pd.read_csv(data_path)
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')

    def stage1_extract_constraints(self, user_query):
        """
        Stage 1: Use LLM to parse user query into JSON constraints.
        """
        prompt = EXTRACTION_PROMPT.format(user_query=user_query)
        response = self.model.generate_content(prompt)
        
        try:
            # Clean up potential markdown formatting
            text = response.text.strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.endswith("```"):
                text = text[:-3]
            
            constraints = json.loads(text)
            return constraints
        except Exception as e:
            print(f"Error parsing JSON: {e}")
            # Fallback defaults
            return {
                "budget": 5000,
                "duration": 1,
                "interests": ["Adventure", "Nature"],
                "group_type": "Solo"
            }

    def stage2_deterministic_filtering(self, constraints):
        """
        Stage 2: Filter the static dataset based on constraints.
        """
        budget = constraints.get("budget", 5000)
        interests = constraints.get("interests", [])
        
        # Helper to clean price
        def parse_price(price_str):
            if pd.isna(price_str): return 0
            if isinstance(price_str, (int, float)): return price_str
            # Remove non-numeric chars except digits
            clean_str = ''.join(filter(str.isdigit, str(price_str)))
            return int(clean_str) if clean_str else 0

        # Create a temporary cost column for filtering
        self.df['parsed_cost'] = self.df['Maximum Price Estimate'].apply(parse_price)
        
        # Filter by Budget
        filtered_df = self.df[self.df['parsed_cost'] <= budget].copy()
        
        # Filter by Interests (Category matching)
        if interests:
            interests_lower = [i.lower() for i in interests]
            
            def match_interest(row):
                # Check if any interest is in the category string (pipe separated)
                categories = str(row['category']).lower()
                return any(interest in categories for interest in interests_lower) or row['rating'] >= 4.7
            
            filtered_df = filtered_df[filtered_df.apply(match_interest, axis=1)]
        
        if filtered_df.empty:
            return self.df.nlargest(5, 'rating')
            
        return filtered_df

    def stage3_generate_itinerary(self, constraints, filtered_df):
        """
        Stage 3: Generate itinerary using LLM and filtered data.
        """
        attractions_list = filtered_df.to_dict(orient='records')
        attractions_str = json.dumps(attractions_list, indent=2)
        
        prompt = GENERATION_PROMPT.format(
            duration=constraints.get("duration", 1),
            interests=", ".join(constraints.get("interests", [])),
            group_type=constraints.get("group_type", "Solo"),
            attractions_list=attractions_str
        )
        
        response = self.model.generate_content(prompt)
        return response.text

    def run_pipeline(self, user_query):
        """
        Execute the full 3-stage pipeline.
        """
        # Stage 1
        constraints = self.stage1_extract_constraints(user_query)
        
        # Stage 2
        filtered_df = self.stage2_deterministic_filtering(constraints)
        
