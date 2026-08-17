"""Script to run 500-event load test against PseudoGram."""
import httpx
import os
import sys
import time
import json
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("PSEUDOGRAM_API_KEY")
BASE_URL = "https://pseudogram-api.onrender.com"
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "http://localhost:8000/webhook")


def start_simulation():
    """Start a 500-event simulation."""
    print(f"Starting simulation...")
    print(f"Webhook URL: {WEBHOOK_URL}")
    
    response = httpx.post(
        f"{BASE_URL}/v1/simulate/start",
        headers={"X-API-Key": API_KEY},
        json={
            "webhook_url": WEBHOOK_URL,
            "count": 500,
            "duration_seconds": 10
        },
        timeout=30.0
    )
    
    if response.status_code != 200:
        print(f"Error starting simulation: {response.status_code}")
        print(response.text)
        sys.exit(1)
    
    data = response.json()
    run_id = data.get("run_id")
    print(f"Simulation started: run_id={run_id}")
    return run_id


def get_truth(run_id: str):
    """Get truth data for a simulation run."""
    print(f"\nFetching truth data for run {run_id}...")
    
    # Wait a bit for simulation to complete
    time.sleep(15)
    
    response = httpx.get(
        f"{BASE_URL}/v1/simulate/{run_id}/truth",
        headers={"X-API-Key": API_KEY},
        timeout=30.0
    )
    
    if response.status_code != 200:
        print(f"Error getting truth: {response.status_code}")
        print(response.text)
        return None
    
    return response.json()


def get_our_stats():
    """Get stats from our application."""
    print("\nFetching our stats...")
    
    # Wait a bit for processing
    time.sleep(5)
    
    response = httpx.get(f"{WEBHOOK_URL.rsplit('/webhook', 1)[0]}/stats", timeout=10.0)
    
    if response.status_code != 200:
        print(f"Error getting stats: {response.status_code}")
        return None
    
    return response.json()


def compare_results(truth, our_stats):
    """Compare truth data with our stats."""
    print("\n" + "="*60)
    print("RESULTS COMPARISON")
    print("="*60)
    
    if not truth or not our_stats:
        print("Could not retrieve data for comparison")
        return
    
    # Parse truth data
    truth_events = truth.get("events", [])
    truth_duplicates = truth.get("duplicate_event_ids", [])
    
    total_events = len(truth_events)
    duplicate_events = len(truth_duplicates)
    unique_events = total_events - duplicate_events
    
    print(f"\nTruth Data:")
    print(f"  Total events sent: {total_events}")
    print(f"  Duplicate events: {duplicate_events}")
    print(f"  Unique events: {unique_events}")
    
    # Count expected DMs (users who matched keywords)
    if "keyword_matches" in truth:
        keyword_matches = truth["keyword_matches"]
        print(f"  Keyword matches: {keyword_matches}")
    
    print(f"\nOur Stats:")
    print(f"  Sent: {our_stats['sent']}")
    print(f"  Failed: {our_stats['failed']}")
    print(f"  Queued: {our_stats['queued']}")
    print(f"  Duplicates blocked: {our_stats['duplicates_blocked']}")
    
    print(f"\nTotal processed: {our_stats['sent'] + our_stats['failed'] + our_stats['queued']}")
    
    print("\n" + "="*60)


def main():
    """Run the load test."""
    if not API_KEY:
        print("Error: PSEUDOGRAM_API_KEY not set")
        sys.exit(1)
    
    print("LinkPlease Load Test")
    print("="*60)
    
    # Start simulation
    run_id = start_simulation()
    
    print(f"\nWaiting for simulation to complete...")
    time.sleep(15)
    
    # Get truth data
    truth = get_truth(run_id)
    
    # Get our stats
    our_stats = get_our_stats()
    
    # Compare
    compare_results(truth, our_stats)
    
    # Save results
    results = {
        "run_id": run_id,
        "truth": truth,
        "our_stats": our_stats
    }
    
    with open("load_test_results.json", "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\nResults saved to load_test_results.json")


if __name__ == "__main__":
    main()
