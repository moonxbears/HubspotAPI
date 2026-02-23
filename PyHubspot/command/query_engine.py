"""
Query Engine
============

Executes parsed queries produced by `Query`.

Execution Modes
---------------

1. Search API Mode (default)
   - Executes SELECT, WHERE, ORDER BY, LIMIT.
   - Uses HubSpot CRM Search API (v3).

2. COUNT Mode
   - Executes a Search API request with limit=1.
   - Returns only the total count.

3. JOIN Mode
   - Executes a JOIN between two CRM objects.
   - Uses:
       - v3 Search API for primary object
       - v4 Associations API for relationship mapping
       - v3 Batch Read API for secondary object
   - Produces a combined rowset.

4. GraphQL Mode
   - Executes raw GraphQL queries against HubSpot's GraphQL endpoint.

Responsibilities
----------------
- Route parsed queries to the correct execution mode.
- Perform JOIN logic by merging primary and secondary object data.
- Handle SELECT * expansion.
- Handle prefixed fields (contacts.firstname, deals.amount).
- Return results in a consistent structure for output formatting.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import math

from PyHubspot.client import HubSpotClient
from PyHubspot.config import PAGINATION_QUERY_LIMIT, PAGINATION_BATCH_LIMIT
import requests

class QueryEngine:
    """
    Executes parsed queries from the Query parser.

    This class contains the logic for:
    - Search API execution
    - COUNT queries
    - JOIN queries (via v4 associations)
    - GraphQL execution
    """
    def __init__(self, client, worker_count=None): 
        self.client = client 
        
        # AUTO = CPU * 5 (good for I/O-bound HTTP) 
        if worker_count is None: 
            import multiprocessing 
            cpu = multiprocessing.cpu_count() 
            self.worker_count = cpu * 5 
        else: self.worker_count = worker_count

    def execute(self, parsed):
        # Normalize SELECT list to lowercase
        # tokens = list of words from the query
        if parsed.get("select"):
            parsed["select"] = [s.lower() for s in parsed["select"]]

        print(f"formatted: {parsed["select"]}")
        if parsed["mode"] == "graphql":
            return self._execute_graphql(parsed["graphql"])

        if parsed["join"]:
            return self._execute_join(parsed)

        if parsed["count"]:
            return self._execute_count(parsed)

        return self._execute_search(parsed)

    # ... existing _execute_search, _execute_count, _execute_graphql ...

    def _split_select_fields(self, parsed):
        """
        Splits SELECT fields into:
        - primary object fields
        - joined object fields
        """
        primary = []
        joined = []

        primary_obj = parsed["object_type"]

        for field in parsed["select"]:
            if "." in field:
                obj, prop = field.split(".", 1)
                if obj == primary_obj:
                    primary.append(prop)
                else:
                    joined.append((obj, prop))
            else:
                # No prefix → assume primary object
                primary.append(field)

        return primary, joined

    def _execute_search(self, parsed):
        """
        Fully handles:
        - AND logic (native HubSpot)
        - OR logic (manual multi-query merge)
        - LIMIT
        - SELECT
        - Normalization
        - Zero-result safety
        """
        primary_fields, joined_fields = self._split_select_fields(parsed)
        parsed["joined_select_fields"] = joined_fields

        obj = parsed["object_type"]
        select_list = [s.lower() for s in parsed["select"]]
        limit = parsed["limit"]
        sorts = parsed["sorts"]
        filters = parsed["filters"]
        logic = parsed["filter_logic"]

        # ------------------------------------------------------------
        # OR LOGIC (manual multi-query merge)
        # ------------------------------------------------------------
    
        if logic == "OR" and len(filters) > 1:
            print("DEBUG: OR logic detected, running multi-query merge")

            merged = {}  # id → row

            for f in filters:
                after = 0
                collected = []
                if limit == None:
                    limit = 100_000_000
                while len(collected) < limit:
                    page_limit = min(PAGINATION_QUERY_LIMIT, limit - len(collected))

                    payload = {
                        "filterGroups": [
                            {"filters": [f]}
                        ],
                        "sorts": sorts,
                        "limit": page_limit,
                        "after": after,
                        "properties": primary_fields,
                    }

                    page = self.client.request(
                        "POST",
                        f"/crm/v3/objects/{obj}/search",
                        data=payload
                    )

                    results = page.get("results", [])
                    collected.extend(results)

                    if "paging" not in page:
                        break

                    after = page["paging"]["next"]["after"]

                # Merge + dedupe
                for r in collected:
                    merged[r["id"]] = r

            # Convert dict → list
            rows = list(merged.values())

            # Apply LIMIT after merge
            rows = rows[:limit]

            # Normalize
            normalized = [
                self._normalize_primary_row(obj, r)
                for r in rows
            ]

            # Apply SELECT
            final = [
                self._apply_select(n, select_list, obj)
                for n in normalized
            ]

            if not final:
                print("No results found.")
                return []

            print("DEBUG ROW:", final[0])
            return final

        # ------------------------------------------------------------
        # AND LOGIC (native HubSpot)
        # ------------------------------------------------------------
        print("DEBUG: AND logic or no filters")

        filter_groups = []
        if filters:
            filter_groups.append({"filters": filters})

        after = 0
        collected = []

        if limit == None:
            limit = 100_000_000
        while len(collected) < limit:
            page_limit = min(PAGINATION_QUERY_LIMIT, limit - len(collected))

            payload = {
                "limit": page_limit,
                "after": after,
                "sorts": sorts,
                "filterGroups": filter_groups,
                "properties": primary_fields,
            }

            page = self.client.request(
                "POST",
                f"/crm/v3/objects/{obj}/search",
                data=payload
            )

            results = page.get("results", [])
            collected.extend(results)

            if "paging" not in page:
                break

            after = page["paging"]["next"]["after"]


        # Normalize
        normalized = [
            self._normalize_primary_row(obj, r)
            for r in collected
        ]

        # Apply SELECT
        final = [
            self._apply_select(n, select_list, obj)
            for n in normalized
        ]

        if not final:
            print("No results found.")
            return []

        print("DEBUG ROW:", final[0])
        return final

    def _execute_graphql(self, gql_body):
        import requests

        url = "https://api.hubapi.com/collector/graphql"
        headers = {
            "Authorization": self.client.headers["Authorization"],
            "Content-Type": "application/json"
        }

        response = requests.post(url, headers=headers, json={"query": gql_body})
        response.raise_for_status()
        return response.json()

    def _execute_join(self, parsed):
        """
        Full JOIN engine with:
        - SQL-style LIMIT
        - JOIN-aware pagination
        - Secondary-side pagination
        - Greedy batching
        - Per-query JOIN cache
        - Parallel execution
        """

        primary_type = parsed["object_type"]
        joins = parsed.get("joins") or ([parsed["join"]] if parsed.get("join") else [])
        total_limit = parsed["limit"]

        # Split filters into primary vs secondary
        primary_filters, join_filters = self._split_filters_for_joins(
            primary_type, joins, parsed["filters"]
        )

        # Prepare primary search object
        primary_parsed = parsed.copy()
        primary_parsed["filters"] = primary_filters
        primary_parsed["join"] = None
        primary_parsed["joins"] = []

        after = 0
        joined_results = []

        # Per-query cache
        secondary_cache = {}

        if total_limit == None:
            total_limit = 100_000_000
        while len(joined_results) < total_limit:
            # Fetch next page of primary rows
            page_limit = min(PAGINATION_QUERY_LIMIT, total_limit - len(joined_results))
            primary_parsed["limit"] = page_limit
            primary_parsed["after"] = after

            primary_page = self._execute_search(primary_parsed)

            # Normalize return shape
            if isinstance(primary_page, list):
                primary_rows = primary_page
            else:
                primary_rows = primary_page.get("results", [])

            if not primary_rows:
                break

            # Normalize primary rows
            current_rows = []
            for r in primary_rows:
                props = r.get("properties") or {}
                #print(f"r: {r}")
                ID = r.get("id")
                isID = ID != None

                if not isID:
                    ID = r.get(f"{primary_type}.id")

                row = {"id": ID}
                for k, v in r.items():
                    row[k] = v

                row[f"{primary_type}.id"] = ID
                current_rows.append(row)

            # Fetch associations for this page (parallel)
            association_map = self._fetch_all_associations_parallel(
                primary_type, current_rows, joins
            )

            # Collect all secondary IDs (greedy)
            all_secondary_ids = set()
            for ids in association_map.values():
                all_secondary_ids.update(ids)

            # Fetch secondary objects (parallel + cache)
            secondary_objects = self._fetch_secondary_objects_batched_parallel(
                joins, all_secondary_ids, secondary_cache
            )

            # Perform JOIN
            for join_spec in joins:
                current_rows = self._join_once(
                    current_rows=current_rows,
                    join_spec=join_spec,
                    join_filters=join_filters.get(join_spec["object"], []),
                    association_map=association_map,
                    secondary_objects=secondary_objects,
                )


            joined_results.extend(current_rows)

            # Stop if no more pages
            if "paging" not in primary_page:
                break

            after = primary_page["paging"]["next"]["after"]

        return {"results": joined_results[:total_limit]}

    def _fetch_all_associations_parallel(self, primary_type, primary_rows, joins):
        """
        Fetch all associations for each primary row in parallel.
        Handles secondary-side pagination.
        Returns: { primary_id: [secondary_ids...] }
        """

        association_map = {row["id"]: [] for row in primary_rows}

        def fetch_for_row(row):
            pid = row["id"]
            collected = []

            for join_spec in joins:
                assoc_type = join_spec["association"]
                secondary_type = join_spec["object"]

                after = 0
                while True:
                    path = f"/crm/v4/objects/{primary_type}/{pid}/associations/{secondary_type}"
                    params = {"limit": PAGINATION_QUERY_LIMIT, "after": after}

                    resp = self.client.request("GET", path, params=params)
                    results = resp.get("results", [])

                    for r in results:
                        ID = r.get("toObjectId")
                        if ID:
                            collected.append(ID)

                    if "paging" not in resp:
                        break

                    after = resp["paging"]["next"]["after"]

            return pid, collected

        with ThreadPoolExecutor(max_workers=self.worker_count) as ex:
            futures = [ex.submit(fetch_for_row, row) for row in primary_rows]
            for f in as_completed(futures):
                pid, ids = f.result()
                association_map[pid] = ids

        return association_map
    
    def _fetch_secondary_objects_batched_parallel(self, joins, all_ids, cache):
        """
        Fetch secondary objects in batches of the pagination limit (default 200), in parallel.
        Uses per-query cache.
        """

        if not all_ids:
            return {}

        # Determine secondary type (single-join assumption)
        secondary_type = joins[0]["object"]

        # Deduplicate + remove cached
        ids_to_fetch = [i for i in all_ids if i not in cache]

        if not ids_to_fetch:
            return cache

        # Batch into chunks of 200 (default pagination limit)
        batches = [
            ids_to_fetch[i:i+PAGINATION_BATCH_LIMIT]
            for i in range(0, len(ids_to_fetch), PAGINATION_BATCH_LIMIT)
        ]

        def fetch_batch(batch):
            data = {
                "properties": ["*"],
                "inputs": [{"id": i} for i in batch]
            }
            resp = self.client.request(
                "POST",
                f"/crm/v3/objects/{secondary_type}/batch/read",
                data=data
            )
            return resp.get("results", [])

        with ThreadPoolExecutor(max_workers=self.worker_count) as ex:
            futures = [ex.submit(fetch_batch, b) for b in batches]
            for f in as_completed(futures):
                for obj in f.result():
                    cache[obj["id"]] = obj

        return cache

    def _join_once(self, current_rows, join_spec, join_filters,
               association_map, secondary_objects):
        """
        JOIN a single level using:
        - association_map
        - secondary_objects (cached)
        """

        secondary_type = join_spec["object"]
        joined = []

        for row in current_rows:
            pid = row["id"]
            secondary_ids = association_map.get(pid, [])

            for sid in secondary_ids:
                sobj = secondary_objects.get(sid)
                if not sobj:
                    continue

                props = sobj.get("properties") or {}

                # Apply JOIN filters
                if not self._row_matches_filters(props, join_filters):
                    continue

                new_row = row.copy()
                for k, v in props.items():
                    new_row[f"{secondary_type}.{k}"] = v
                new_row[f"{secondary_type}.id"] = sid

                joined.append(new_row)

        return joined

    def _apply_client_side_filters(self, rows, filters):
        """
        Apply filters referencing secondary fields (e.g., deals.amount > 10000).
        """

        def matches(row, f):
            field = f["propertyName"]
            op = f["operator"]

            if op == "IN":
                return row.get(field) in f.get("values", [])

            if field not in row:
                return False

            val = row[field]
            cmp = f.get("value")

            if op == "EQ": return str(val) == str(cmp)
            if op == "NEQ": return str(val) != str(cmp)
            if op == "GT": return float(val) > float(cmp)
            if op == "GTE": return float(val) >= float(cmp)
            if op == "LT": return float(val) < float(cmp)
            if op == "LTE": return float(val) <= float(cmp)

            return True

        return [r for r in rows if all(matches(r, f) for f in filters)]

    def _split_filters_for_joins(self, primary_type, joins, filters):
        join_objects = {j["object"] for j in joins}
        join_filters = {obj: [] for obj in join_objects}
        primary_filters = []

        for f in filters or []:
            field = f["propertyName"]

            if "." in field:
                prefix, name = field.split(".", 1)

                # Secondary filter
                if prefix in join_objects:
                    jf = f.copy()
                    jf["propertyName"] = f"{prefix}.{name}"
                    join_filters[prefix].append(jf)
                    continue

                # Primary filter with prefix
                if prefix == primary_type:
                    pf = f.copy()
                    pf["propertyName"] = name
                    primary_filters.append(pf)
                    continue

                # Unknown prefix → treat as primary
                primary_filters.append(f)
                continue

            # Unqualified → primary
            primary_filters.append(f)

        return primary_filters, join_filters
    
    def _normalize_primary_row(self, obj_type, r):
        props = r.get("properties") or {}
        row = {}

        # Include unprefixed id so SELECT id works
        row["id"] = r["id"]

        # Include unprefixed properties
        for k, v in props.items():
            row[k.lower()] = v

        # Do NOT include prefixed keys here
        return row

    def _apply_select(self, row, select_list, primary_obj):
        if select_list == ["*"]:
            return row

        out = {}

        for field in select_list:
            if "." in field:
                obj, prop = field.split(".", 1)
                key = f"{obj}.{prop}"
                if prop in row:
                    out[field] = row[prop]
            else:
                # unprefixed → primary object
                if field in row:
                    out[field] = row[field]
                else:
                    key = f"{primary_obj}.{field}"
                    if key in row:
                        out[field] = row[key]

        return out

