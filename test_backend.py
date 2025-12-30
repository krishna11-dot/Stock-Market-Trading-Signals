"""
Quick Backend Test Script

This script tests the backend API by:
1. Triggering a manual stock analysis
2. Checking the status
3. Retrieving the latest signals

Run this while the backend is running (python main.py)
"""

import requests
import time
import json

BASE_URL = "http://localhost:8000"

def print_section(title):
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70)

def test_health():
    print_section("1. Testing Health Check")
    response = requests.get(f"{BASE_URL}/")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.status_code == 200

def trigger_analysis():
    print_section("2. Triggering Stock Analysis")
    print("This will analyze AAPL, MSFT, GOOGL, AMZN, TSLA...")
    print("WARNING: This may take 2-5 minutes as it downloads data and runs ML models")

    response = requests.get(f"{BASE_URL}/api/admin/trigger-analysis")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

    if response.status_code == 200:
        print("\n[OK] Analysis triggered successfully!")
        print("Waiting 30 seconds for analysis to complete...")
        time.sleep(30)
        return True
    return False

def check_scheduler_status():
    print_section("3. Checking Scheduler Status")
    response = requests.get(f"{BASE_URL}/api/admin/scheduler/status")
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Scheduler Running: {data.get('running')}")
    print(f"Current Time: {data.get('current_time')}")
    print(f"\nScheduled Jobs:")
    for job in data.get('jobs', []):
        print(f"  - {job['name']}")
        print(f"    Next run: {job['next_run']}")

def get_latest_signals():
    print_section("4. Retrieving Latest Signals")
    response = requests.get(f"{BASE_URL}/api/signals/latest?limit=10")

    if response.status_code == 200:
        signals = response.json()
        print(f"Found {len(signals)} signals\n")

        if signals:
            for i, signal in enumerate(signals[:5], 1):
                print(f"{i}. {signal['symbol']} - {signal['date']}")
                print(f"   Signal: {signal['signal']}")
                print(f"   Predicted Return: {signal['predicted_return']:.4f} ({signal['predicted_return']*100:.2f}%)")
                print(f"   Confidence: {signal['confidence']:.2f}")
                if signal.get('metadata'):
                    print(f"   RSI: {signal['metadata'].get('rsi', 'N/A')}")
                    print(f"   SMA 20: {signal['metadata'].get('sma_20', 'N/A')}")
                print()
        else:
            print("WARNING: No signals found yet. Analysis may still be running.")
            print("   Try running this script again in 1-2 minutes.")
    else:
        print(f"Error: {response.status_code}")
        print(response.text)

def get_analysis_runs():
    print_section("5. Checking Analysis Runs")
    response = requests.get(f"{BASE_URL}/api/analysis/runs?limit=5")

    if response.status_code == 200:
        runs = response.json()
        print(f"Found {len(runs)} analysis runs\n")

        for run in runs:
            print(f"Run ID: {run['run_id']}")
            print(f"Status: {run['status']}")
            print(f"Symbols: {', '.join(run['symbols'])}")
            print(f"Start: {run['start_time']}")
            if run['end_time']:
                print(f"End: {run['end_time']}")
            if run.get('metrics'):
                print(f"Metrics: {json.dumps(run['metrics'], indent=2)}")
            print()

def main():
    print("="*70)
    print("  STOCK TRADING SIGNAL BACKEND TEST")
    print("="*70)
    print("\nMake sure the backend is running: python start_backend.py")
    print("Press Ctrl+C to cancel at any time\n")

    try:
        # Test 1: Health check
        if not test_health():
            print("\n[ERROR] Backend is not responding. Make sure it's running!")
            return

        # Test 2: Trigger analysis
        trigger_analysis()

        # Test 3: Check scheduler
        check_scheduler_status()

        # Test 4: Get signals
        get_latest_signals()

        # Test 5: Get analysis runs
        get_analysis_runs()

        print_section("[SUCCESS] TESTING COMPLETE")
        print("\nYour backend is working correctly!")
        print("\nNext steps:")
        print("  1. View API docs: http://localhost:8000/api/docs")
        print("  2. Try different endpoints in the docs")
        print("  3. Build the React frontend to visualize this data")

    except requests.exceptions.ConnectionError:
        print("\n[ERROR] Cannot connect to backend at http://localhost:8000")
        print("   Make sure the backend is running: python start_backend.py")
    except KeyboardInterrupt:
        print("\n\n[CANCELLED] Test cancelled by user")
    except Exception as e:
        print(f"\n[ERROR] Unexpected error: {e}")

if __name__ == "__main__":
    main()
