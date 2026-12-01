import io
import sys
import subprocess
import hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import joblib

def check_dl_weights():
    print("=" * 80)
    print("     DL STATE DICT INTEGRITY CHECK: CURRENT VS TAG pre-release-v3      ")
    print("=" * 80)
    models_dir = Path("outputs/models")
    dl_files = sorted(models_dir.glob("dl_*.joblib"))
    
    matches = 0
    mismatches = 0
    results = []
    
    for f in dl_files:
        curr_obj = joblib.load(f)
        curr_sd = curr_obj.dl_state_dict
        
        rel_path = f"outputs/models/{f.name}"
        git_bytes = subprocess.check_output(["git", "show", f"pre-release-v3:{rel_path}"])
        old_obj = joblib.load(io.BytesIO(git_bytes))
        old_sd = old_obj.dl_state_dict
        
        # Check keys
        keys_curr = sorted(curr_sd.keys())
        keys_old = sorted(old_sd.keys())
        same_keys = (keys_curr == keys_old)
        
        # Compute deterministic SHA-256 over all parameter arrays
        hasher_curr = hashlib.sha256()
        hasher_old = hashlib.sha256()
        arrays_equal = True
        
        for k in keys_curr:
            hasher_curr.update(k.encode())
            hasher_curr.update(curr_sd[k].tobytes())
            hasher_old.update(k.encode())
            hasher_old.update(old_sd[k].tobytes())
            if not np.array_equal(curr_sd[k], old_sd[k]):
                arrays_equal = False
                
        h_curr = hasher_curr.hexdigest()
        h_old = hasher_old.hexdigest()
        
        is_match = same_keys and arrays_equal and (h_curr == h_old)
        if is_match:
            matches += 1
            status = "MATCH"
        else:
            mismatches += 1
            status = "MISMATCH"
            
        results.append({
            "file": f.name,
            "status": status,
            "sha256_sd": h_curr,
            "params_count": len(keys_curr)
        })
        print(f"{f.name:<32} | {status} | SHA-256: {h_curr[:16]}... ({len(keys_curr)} param tensors)")
        
    print("-" * 80)
    print(f"Summary: {matches} MATCHES, {mismatches} MISMATCHES out of {len(dl_files)} DL models.")
    return results

if __name__ == "__main__":
    check_dl_weights()
