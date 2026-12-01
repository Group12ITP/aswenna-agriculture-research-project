"""Run this script inside the test_notorch_venv to verify tree predictions work without torch."""
import sys

# Confirm torch is not available
try:
    import torch
    print("ERROR: torch is present - not a clean test")
    sys.exit(1)
except ImportError:
    print("Good: torch not available (ImportError)")

sys.path.insert(0, r'C:\Users\ASUS\Desktop\research model')
from app import simulate, SimulateRequest, health

print("health:", health())

req = SimulateRequest(
    crop='Paddy', season='Maha', district='Anuradhapura',
    irrigation='Irrigated', area_acres=2.0, seed_kg_total=100, urea_kg_total=120
)
res = simulate(req)
rng = res['pricing']['expenditure_range_rs']
print("Paddy tree range (no torch):", rng)
assert 115000 < rng['low'] < 130000, f"low out of range: {rng['low']}"
assert 200000 < rng['high'] < 225000, f"high out of range: {rng['high']}"
print("All assertions passed.")
