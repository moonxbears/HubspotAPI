import csv
import json
from pathlib import Path


def export_csv(rows, path):
    path = Path(path)

    if not rows:
        path.write_text("", encoding="utf-8")
        return

    keys = sorted(rows[0].keys())

    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def export_json(rows, path):
    path = Path(path)
    with path.open("w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2)


def export_ndjson(rows, path):
    path = Path(path)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def export_results(rows, path):
    """
    Dispatches to the correct exporter based on file extension.
    """
    path = str(path).lower()

    if path.endswith(".csv"):
        return export_csv(rows, path)

    if path.endswith(".json"):
        return export_json(rows, path)

    if path.endswith(".ndjson") or path.endswith(".jsonl"):
        return export_ndjson(rows, path)

    raise ValueError(f"Unsupported export format: {path}")
