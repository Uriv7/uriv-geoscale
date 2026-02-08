import asyncio
import aiohttp
import time

# Configuration
URL = "http://0.0.0.0:8000/search/name?query=Delhi"
TOTAL_REQUESTS = 20000  # Total requests to send
CONCURRENCY = 500       # How many users hitting at once

async def send_request(session, req_id):
    try:
        async with session.get(URL) as response:
            status = response.status
            await response.read()
            return status
    except Exception:
        return "FAILED"

async def run_test():
    async with aiohttp.ClientSession() as session:
        print(f"🚀 Testing {TOTAL_REQUESTS} requests with concurrency of {CONCURRENCY}...")
        start_time = time.perf_counter()
        
        tasks = [send_request(session, i) for i in range(TOTAL_REQUESTS)]
        # Use a semaphore to control concurrency
        sem = asyncio.Semaphore(CONCURRENCY)
        
        async def sem_task(task):
            async with sem:
                return await task

        results = await asyncio.gather(*(sem_task(t) for t in tasks))
        
        end_time = time.perf_counter()
        duration = end_time - start_time
        
        # Calculate Stats
        success = results.count(200)
        failed = len(results) - success
        rps = TOTAL_REQUESTS / duration

        print("\n--- 📊 TEST RESULTS ---")
        print(f"Total Time:     {duration:.2f} seconds")
        print(f"Req/Second:     {rps:.2f}")
        print(f"✅ Successes:   {success} ({(success/TOTAL_REQUESTS)*100:.1f}%)")
        print(f"❌ Failures:    {failed} ({(failed/TOTAL_REQUESTS)*100:.1f}%)")

if __name__ == "__main__":
    asyncio.run(run_test())