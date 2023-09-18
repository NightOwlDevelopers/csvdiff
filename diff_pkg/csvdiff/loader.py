import csv
from csvdiff.errors import CSVDiffError

def load_csv(file_path, key):
    try:
        with open(file_path, mode='r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                raise CSVDiffError("Empty CSV file")
            if key not in reader.fieldnames:
                raise CSVDiffError(f"Key column '{key}' not found in CSV header")
            
            rows = []
            row_map = {}
            for row in reader:
                k_val = row.get(key)
                if k_val is None:
                    raise CSVDiffError(f"Row missing key column '{key}'")
                row_map[k_val] = dict(row)
                rows.append(k_val)
            return row_map, rows, reader.fieldnames
    except Exception as e:
        if isinstance(e, CSVDiffError):
            raise
        raise CSVDiffError(str(e))
