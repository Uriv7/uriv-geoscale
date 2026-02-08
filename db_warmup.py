import asyncio
import asyncpg

async def warmup():
    try:
        conn = await asyncpg.connect(
            user='uriv_admin', 
            password='uriv_secure_pass',
            database='uriv_geoscale', 
            host='127.0.0.1',
            port='5432'
        )
        
        total_updated = 0
        print("🚀 Starting Batch Update for 200M nodes...")

        while True:
            # Update 100k at a time for stability on Mac
            res = await conn.execute("""
                UPDATE planet_osm_point 
                SET geom_4326 = ST_Transform(way, 4326) 
                WHERE geom_4326 IS NULL 
                AND osm_id IN (
                    SELECT osm_id FROM planet_osm_point 
                    WHERE geom_4326 IS NULL 
                    LIMIT 100000
                )
            """)
            
            # Parse response like "UPDATE 100000"
            parts = res.split(" ")
            count = int(parts[1]) if len(parts) > 1 else 0
            
            if count == 0:
                print("🏁 All rows updated! Database is production-ready.")
                break
                
            total_updated += count
            print(f"✅ Updated {count} rows... Total: {total_updated}")
            
            # 0.5s pause helps prevent the MacBook from overheating
            await asyncio.sleep(0.5)

        await conn.close()
    except Exception as e:
        print(f"❌ Connection Error: {e}")

if __name__ == "__main__":
    asyncio.run(warmup())
