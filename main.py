from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
from datetime import datetime
import pandas as pd
from functools import lru_cache

app = FastAPI()

# Enable CORS for all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load CSV data once at startup
df = pd.read_csv("csv.csv")
df['timestamp'] = pd.to_datetime(df['timestamp'])

# Simple dictionary-based cache
cache = {}

def generate_cache_key(location: Optional[str], sensor: Optional[str], 
                       start_date: Optional[str], end_date: Optional[str]) -> str:
    """Generate cache key from query parameters"""
    return f"{location}|{sensor}|{start_date}|{end_date}"

@app.get("/stats")
def get_stats(
    location: Optional[str] = Query(None, description="Filter by location (e.g., zone-a)"),
    sensor: Optional[str] = Query(None, description="Filter by sensor type"),
    start_date: Optional[str] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[str] = Query(None, description="End date (ISO format)")
):
    """
    Get statistics for sensor data with optional filters.
    Returns count, avg, min, max for the filtered data.
    Implements caching with X-Cache header.
    """
    # Generate cache key
    cache_key = generate_cache_key(location, sensor, start_date, end_date)
    
    # Check cache
    if cache_key in cache:
        return {
            **cache[cache_key],
            "X-Cache": "HIT"
        }
    
    # Filter data
    filtered_df = df.copy()
    
    if location:
        filtered_df = filtered_df[filtered_df['location'] == location]
    
    if sensor:
        filtered_df = filtered_df[filtered_df['sensor'] == sensor]
    
    if start_date:
        start = pd.to_datetime(start_date, utc=True)
        filtered_df = filtered_df[filtered_df['timestamp'] >= start]
    
    if end_date:
        end = pd.to_datetime(end_date, utc=True)
        filtered_df = filtered_df[filtered_df['timestamp'] <= end]
    
    # Calculate statistics
    if len(filtered_df) == 0:
        result = {
            "stats": {
                "count": 0,
                "avg": 0,
                "min": 0,
                "max": 0
            }
        }
    else:
        result = {
            "stats": {
                "count": int(filtered_df['value'].count()),
                "avg": round(float(filtered_df['value'].mean()), 1),
                "min": round(float(filtered_df['value'].min()), 1),
                "max": round(float(filtered_df['value'].max()), 1)
            }
        }
    
    # Store in cache
    cache[cache_key] = result
    
    # Return with X-Cache: MISS header
    return {
        **result,
        "X-Cache": "MISS"
    }

if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
