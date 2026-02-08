import asyncpg
import requests
import asyncio
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional

app = FastAPI(title="URIV-GEOSCALE PRO: 20K Cluster")

# CORS for high-traffic production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global pool with high-concurrency settings
pool: Optional[asyncpg.Pool] = None

@app.on_event("startup")
async def startup():
    global pool
    pool = await asyncpg.create_pool(
        dsn="postgres://uriv_admin:uriv_secure_pass@127.0.0.1:5432/uriv_geoscale",
        min_size=20,       # Keep 20 connections warm at all times
        max_size=100,      # Expand to 100 during 20k user spikes
        max_queries=1000,  # Recycle connections to prevent memory leaks
        command_timeout=5  # Kill queries taking > 5s to save the CPU
    )

@app.on_event("shutdown")
async def shutdown():
    if pool:
        await pool.close()

# 🔎 1. Optimized Search (Uses the new geom_4326 column)
@app.get("/search/name")
async def search_name(query: str = Query(..., min_length=2)):
    if not pool: raise HTTPException(500, "DB Pool not ready")
    
    async with pool.acquire() as conn:
        # Optimized SQL: Removed ST_Transform for speed
        # Priority: Exact match first, then partial match
        sql = """
            SELECT name, 
                   ST_Y(geom_4326) as lat, 
                   ST_X(geom_4326) as lon 
            FROM planet_osm_point 
            WHERE name ILIKE $1 
            ORDER BY (name = $2) DESC, length(name) ASC
            LIMIT 1;
        """
        result = await conn.fetchrow(sql, f"%{query}%", query)
        
        if result:
            return dict(result)
        raise HTTPException(status_code=404, detail="Location not found")

# 📍 2. Reverse Geocoding (With Fail-safe)
@app.get("/search/reverse")
async def reverse_geocode(lat: float, lon: float):
    # For 20k users, Nominatim (Public) will rate-limit you. 
    # This logic includes a fallback to raw coordinates.
    url = f"https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=json"
    headers = {'User-Agent': 'URIV-GEOSCALE-PRO-Cluster'}
    
    try:
        # Use a short timeout for the external API call
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, lambda: requests.get(url, headers=headers, timeout=2))
        data = response.json()
        return {"address": data.get("display_name", f"Point at {lat}, {lon}")}
    except Exception:
        return {"address": f"Exact Coordinates: {lat}, {lon} (Network Busy)"}

# 🗺️ 3. Forward Geocoding (External Fallback)
@app.get("/search/address")
async def geocode(address: str):
    india_box = "68.1,35.5,97.4,6.7" 
    url = f"https://nominatim.openstreetmap.org/search?q={address}&format=json&limit=1&viewbox={india_box}&bounded=1"
    
    try:
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, lambda: requests.get(url, headers={'User-Agent': 'URIV-GEOSCALE'}, timeout=3))
        r = response.json()
        if r:
            return {"lat": r[0]["lat"], "lon": r[0]["lon"], "display_name": r[0]["display_name"]}
        return {"error": "Not found"}
    except:
        raise HTTPException(500, "External Geocoder Timeout")