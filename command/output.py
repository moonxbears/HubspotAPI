"""
Output Formatting
=================

Provides formatting utilities for CLI output.

Supported Formats:
    - table (default)
    - json
    - csv

Responsibilities:
    - Pretty-print tables using tabulate
    - Write CSV files
    - Pretty-print JSON
"""

import csv
import json
from tabulate import tabulate

def print_output(data, format="table"):
    if format == "json":
        print(json.dumps(data, indent=2))
        return

    if format == "csv":
        if isinstance(data, dict) and "results" in data:
            rows = data["results"]
        else:
            rows = data

        if not rows:
            print("")
            return

        writer = csv.DictWriter(
            open("output.csv", "w", newline="", encoding="utf-8"),
            fieldnames=rows[0].keys()
        )
        writer.writeheader()
        writer.writerows(rows)
        print("CSV written to output.csv")
        return

    # Default: table
    if isinstance(data, dict) and "results" in data:
        rows = data["results"]
    else:
        rows = data

    if not rows:
        print("No results")
        return

    print(tabulate(rows, headers="keys", tablefmt="fancy_grid"))
