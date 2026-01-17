#!/usr/bin/env python
"""Test script for backend API endpoints."""

import sys
import json
import time
import subprocess
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import requests


def test_backend():
    """Test all backend API endpoints."""
    BASE_URL = "http://127.0.0.1:8000"

    print("=" * 60)
    print("Xianxia World Engine - Backend API Test")
    print("=" * 60)
    print()

    # Test 1: Root endpoint
    print("[1/7] Testing GET / ...")
    try:
        r = requests.get(f"{BASE_URL}/")
        assert r.status_code == 200
        assert r.json()["name"] == "Xianxia World Engine API"
        print("  [OK] Root endpoint working")
    except Exception as e:
        print(f"  [FAIL] {e}")
        print("\n  Is the backend running? Run: python backend/main.py")
        return False

    # Test 2: New game
    print("[2/7] Testing POST /api/new_game ...")
    r = requests.post(f"{BASE_URL}/api/new_game", json={"seed": 12345})
    assert r.status_code == 200
    data = r.json()
    assert "state" in data
    assert "state_hash" in data
    event_log = []
    print(f"  [OK] New game created, StateHash: {data['state_hash'][:16]}...")

    # Test 3: Step (move action)
    print("[3/7] Testing POST /api/step (move) ...")
    r = requests.post(f"{BASE_URL}/api/step", json={
        "event_log": event_log,
        "action": "move",
        "params": {"seed": 12345, "turn": 1, "from": "origin", "target": "forest"}
    })
    assert r.status_code == 200
    data = r.json()
    event_log.extend(data["new_events"])
    assert len(event_log) > 0
    print(f"  [OK] Move action processed, {len(event_log)} events")

    # Test 4: Step (turn end)
    print("[4/7] Testing POST /api/step (turn_end) ...")
    r = requests.post(f"{BASE_URL}/api/step", json={
        "event_log": event_log,
        "action": "end_turn",
        "params": {"seed": 12345, "turn": 1}
    })
    assert r.status_code == 200
    data = r.json()
    event_log.extend(data["new_events"])
    print(f"  [OK] Turn ended, {len(event_log)} total events")

    # Test 5: Get state
    print("[5/7] Testing GET /api/state ...")
    r = requests.get(f"{BASE_URL}/api/state", params={
        "event_log": json.dumps(event_log),
        "seed": 12345
    })
    assert r.status_code == 200
    data = r.json()
    assert data["turn"] == 1
    print(f"  [OK] State retrieved, turn {data['turn']}")

    # Test 6: Replay verification
    print("[6/7] Testing POST /api/replay ...")
    r = requests.post(f"{BASE_URL}/api/replay", json={
        "event_log": event_log,
        "slot": "test"
    })
    assert r.status_code == 200
    data = r.json()
    assert data["match"] is True
    print(f"  [OK] Replay verified, hashes match")

    # Test 7: Save game
    print("[7/7] Testing POST /api/save ...")
    r = requests.post(f"{BASE_URL}/api/save", json={
        "event_log": event_log,
        "slot": "test_backend"
    })
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    print(f"  [OK] Game saved to slot 'test_backend'")

    print()
    print("=" * 60)
    print("[SUCCESS] All API tests passed!")
    print("=" * 60)
    return True


if __name__ == "__main__":
    try:
        success = test_backend()
        sys.exit(0 if success else 1)
    except requests.exceptions.ConnectionError:
        print("\n[ERROR] Could not connect to backend")
        print("  Make sure the backend is running: python backend/main.py")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
