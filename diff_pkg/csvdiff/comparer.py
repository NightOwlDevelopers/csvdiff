from typing import Dict, Any, List

def compute_changes(base_map: Dict[str, Any], delta_map: Dict[str, Any], base_keys: List[str], delta_keys: List[str], all_fields: List[str], key: str):
    added = []
    removed = []
    modified = {}
    
    seen_delta = set()
    unique_delta_keys = []
    for k in delta_keys:
        if k not in seen_delta:
            seen_delta.add(k)
            unique_delta_keys.append(k)
            
    seen_base = set()
    unique_base_keys = []
    for k in base_keys:
        if k not in seen_base:
            seen_base.add(k)
            unique_base_keys.append(k)

    # Added
    for k in unique_delta_keys:
        if k not in base_map:
            added.append(delta_map[k])
            
    # Removed
    for k in unique_base_keys:
        if k not in delta_map:
            removed.append(base_map[k])
            
    # Modified
    for k in unique_delta_keys:
        if k in base_map:
            b_row = base_map[k]
            d_row = delta_map[k]
            changes = {}
            for f in all_fields:
                if f == key:
                    continue
                b_val = b_row.get(f, "")
                d_val = d_row.get(f, "")
                if b_val != d_val:
                    changes[f] = {"from": b_val, "to": d_val}
            if changes:
                modified[k] = changes
                
    return added, removed, modified
