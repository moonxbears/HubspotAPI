"""
Batch Import/Export
===================

Provides CSV import/export functionality for any HubSpot object or custom object.

Features
--------

Export:
    export_to_csv(object_type, csv_path, properties=None, batch_size=100)
    - Reads all records using pagination.
    - Flattens properties into CSV rows.
    - Writes a complete CSV file.

Import:
    import_from_csv(object_type, csv_path, id_column="id", batch_size=100)
    - Reads CSV rows.
    - Detects create vs update based on presence of ID.
    - Uses v3 batch create/update APIs.
    - Supports any object type (including custom objects).

Responsibilities
----------------
- Handle pagination for large exports.
- Handle batching for large imports.
- Provide deterministic, crash-safe import/export behavior.
"""

import csv
from PyHubspot.client import HubSpotClient
from PyHubspot.config import PAGINATION_QUERY_LIMIT

class HubSpotBatch:
    """
    Handles batch import/export operations for HubSpot CRM objects.

    Supports:
    - CSV export
    - CSV import
    - Batch create/update
    - Automatic batching and pagination
    """

    def __init__(self):
        self.client = HubSpotClient()

    # -----------------------------
    # BATCH READ (EXPORT)
    # -----------------------------
    def export_to_csv(self, object_type, csv_path, properties=None, batch_size=PAGINATION_QUERY_LIMIT):
        after = None
        all_rows = []

        while True:
            params = {"limit": batch_size}
            if after:
                params["after"] = after
            if properties:
                params["properties"] = properties

            response = self.client.request(
                "GET",
                f"/crm/v3/objects/{object_type}",
                params=params
            )

            results = response.get("results", [])
            if not results:
                break

            for obj in results:
                row = {"id": obj["id"]}
                props = obj.get("properties", {})
                for k, v in props.items():
                    row[k] = v
                all_rows.append(row)

            after = response.get("paging", {}).get("next", {}).get("after")
            if not after:
                break

        # Write CSV
        if all_rows:
            fieldnames = sorted(all_rows[0].keys())
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(all_rows)

        return {"exported": len(all_rows), "file": csv_path}

    # -----------------------------
    # BATCH WRITE (IMPORT)
    # -----------------------------
    def import_from_csv(self, object_type, csv_path, id_column="id", batch_size=PAGINATION_QUERY_LIMIT):
        created = 0
        updated = 0

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        batch = []
        for row in rows:
            obj_id = row.get(id_column)
            properties = {k: v for k, v in row.items() if k != id_column and v != ""}

            if obj_id:
                batch.append({"id": obj_id, "properties": properties})
            else:
                batch.append({"properties": properties})

            if len(batch) == batch_size:
                c, u = self._process_batch(object_type, batch)
                created += c
                updated += u
                batch = []

        if batch:
            c, u = self._process_batch(object_type, batch)
            created += c
            updated += u

        return {"created": created, "updated": updated}

    # -----------------------------
    # INTERNAL BATCH PROCESSOR
    # -----------------------------
    def _process_batch(self, object_type, batch):
        create_batch = [b for b in batch if "id" not in b]
        update_batch = [b for b in batch if "id" in b]

        created = 0
        updated = 0

        # CREATE
        if create_batch:
            payload = {"inputs": create_batch}
            resp = self.client.request(
                "POST",
                f"/crm/v3/objects/{object_type}/batch/create",
                data=payload
            )
            created += len(resp.get("results", []))

        # UPDATE
        if update_batch:
            payload = {"inputs": update_batch}
            resp = self.client.request(
                "POST",
                f"/crm/v3/objects/{object_type}/batch/update",
                data=payload
            )
            updated += len(resp.get("results", []))

        return created, updated
