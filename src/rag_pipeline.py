import json
import pandas as pd
import google.generativeai as genai
from .prompts import EXTRACTION_PROMPT, GENERATION_PROMPT

class SmartTripRAG:
    def __init__(self, api_key, data_path="cdo_attractions.csv"):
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
        
        # Filter by Budget (Cost <= Budget) - Simple heuristic: individual activity cost shouldn't exceed total budget
        # In a real app, we might sum costs, but here we filter affordable items.
        filtered_df = self.df[self.df['cost'] <= budget].copy()
        
        # Filter by Interests (Category matching)
        # If interests are provided, boost or filter. Here we'll do a soft filter: 
        # Include items that match interests OR are highly rated (> 4.5) generic attractions
        if interests:
            # Normalize strings for comparison
            interests_lower = [i.lower() for i in interests]
            
            def match_interest(row):
                return row['category'].lower() in interests_lower or row['rating'] >= 4.7
            
            filtered_df = filtered_df[filtered_df.apply(match_interest, axis=1)]
        
        if filtered_df.empty:
            # Fallback to top rated if filtering is too strict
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
        
        # Stage 3
        itinerary = self.stage3_generate_itinerary(constraints, filtered_df)
        
        return {
            "constraints": constraints,
            "filtered_data": filtered_df,
            "itinerary": itinerary
        }
