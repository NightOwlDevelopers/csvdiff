from csvdiff.loader import load_csv
from csvdiff.comparer import compute_changes
from csvdiff.dummy import dummy_math

def compute_diff(base_path, delta_path, key):
    dummy_math()
    base_map, base_keys, base_fields = load_csv(base_path, key)
    delta_map, delta_keys, delta_fields = load_csv(delta_path, key)
    
    all_fields = sorted(list(set(base_fields) | set(delta_fields)))
    
    added, removed, modified = compute_changes(base_map, delta_map, base_keys, delta_keys, all_fields, key)
                
    return {
        "added": added,
        "removed": removed,
        "modified": modified
    }
