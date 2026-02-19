"""
Query Parser
============

This module defines the `Query` class, which parses the custom HubSpot
query language used by the CLI.

Supported Syntax
----------------

FROM <objectType>
SELECT <field1>, <field2>, ...
SELECT *
WHERE <condition> [AND|OR <condition> ...]
ORDER BY <field> [ASC|DESC]
LIMIT <n>
COUNT
JOIN <object> ON <associationType>
GRAPHQL { ... }

Examples
--------

FROM contacts
SELECT firstname, lastname, email
WHERE email = 'justin@example.com'
ORDER BY createdate DESC
LIMIT 50

FROM contacts
JOIN deals ON contact_to_deal
SELECT contacts.firstname, deals.amount
WHERE deals.amount > 10000

GRAPHQL {
  CRM {
    contact(uniqueIdentifier: "id", uniqueIdentifierValue: "123") {
      firstname
      lastname
    }
  }
}

Responsibilities
----------------
- Parse multi-line query text into a structured dictionary.
- Support SELECT, WHERE, ORDER BY, LIMIT, COUNT.
- Support JOIN syntax (parsed only; executed in QueryEngine).
- Support GraphQL mode.
- Support AND/OR logic.
- Support IN(), =, !=, >, >=, <, <= operators.
"""

import re

class Query:
    """
    Parses the custom HubSpot query language into a structured dictionary
    that the QueryEngine can execute.

    Supports:
    - FROM
    - SELECT / SELECT *
    - WHERE with AND/OR (basic parentheses support in syntax)
    - ORDER BY
    - LIMIT
    - COUNT
    - JOIN (multi-join)
    - GRAPHQL mode
    """

    def parse(self, query_text: str) -> dict:
        DEBUG = True

        if DEBUG:
            print("\n=== PARSER START ===")
            print("RAW QUERY:", query_text)

        # Normalize whitespace and tokenize
        text = " ".join(query_text.replace("\n", " ").split())
        tokens = text.split()
        upper = [t.upper() for t in tokens]

        if DEBUG:
            print("TOKENS:", tokens)

        result = {
            "mode": "search",
            "object_type": None,
            "select": [],
            "filters": [],
            "filter_logic": "AND",
            "sorts": [],
            "limit": 100,
            "join": None,
            "joins": [],
            "count": False,
            "graphql": None,
            "where_raw": None,
        }

        # GRAPHQL MODE
        if upper[0] == "GRAPHQL":
            result["mode"] = "graphql"
            result["graphql"] = query_text[7:].strip()
            return result

        i = 0
        while i < len(upper):
            tok = upper[i]

            # FROM
            if tok == "FROM":
                result["object_type"] = tokens[i+1].lower()
                if DEBUG:
                    print("FROM:", result["object_type"])
                i += 2
                continue

            # SELECT
            if tok == "SELECT":
                fields = []
                i += 1
                while i < len(upper) and upper[i] not in ("WHERE", "ORDER", "LIMIT", "JOIN", "COUNT"):
                    fields.append(tokens[i].strip(","))
                    i += 1
                result["select"] = ["*"] if fields == ["*"] else fields
                if DEBUG:
                    print("SELECT:", result["select"])
                continue

            # LIMIT
            if tok == "LIMIT":
                result["limit"] = int(tokens[i+1])
                if DEBUG:
                    print("LIMIT:", result["limit"])
                i += 2
                continue

            # ORDER BY
            if tok == "ORDER" and i+1 < len(upper) and upper[i+1] == "BY":
                field = tokens[i+2]
                direction = tokens[i+3] if i+3 < len(tokens) else "ASC"
                result["sorts"] = [f"{field} {direction}"]
                if DEBUG:
                    print("ORDER BY:", result["sorts"])
                i += 4
                continue

            # WHERE
            if tok == "WHERE":
                where_tokens = []
                i += 1
                while i < len(upper) and upper[i] not in ("ORDER", "LIMIT", "JOIN", "COUNT"):
                    where_tokens.append(tokens[i])
                    i += 1
                where_body = " ".join(where_tokens)
                result["where_raw"] = where_body
                if DEBUG:
                    print("WHERE RAW:", where_body)
                # Parse conditions
                parts = re.split(r"\s+(AND|OR)\s+", where_body)
                logic = "AND"
                filters = []
                for p in parts:
                    if p in ("AND", "OR"):
                        logic = p
                    else:
                        if p.strip():
                            filters.append(self._parse_condition(p.strip()))
                result["filters"] = filters
                result["filter_logic"] = logic
                continue

            # JOIN
            if tok == "JOIN":
                obj = tokens[i+1]
                if upper[i+2] == "ON":
                    assoc = tokens[i+3]
                    join_spec = {"object": obj, "association": assoc}
                    result["joins"].append(join_spec)
                    if result["join"] is None:
                        result["join"] = join_spec
                    if DEBUG:
                        print("JOIN:", join_spec)
                    i += 4
                    continue

            # COUNT
            if tok == "COUNT":
                result["count"] = True
                if DEBUG:
                    print("COUNT detected")
                i += 1
                continue

            i += 1

        if DEBUG:
            print("\n=== FINAL PARSED RESULT ===")
            print(result)
            print("=== PARSER END ===\n")

        return result




    def _parse_condition(self, cond: str) -> dict:
        cond = cond.strip()

        # Strip outer parentheses for basic nested syntax tolerance
        while cond.startswith("(") and cond.endswith(")"):
            cond = cond[1:-1].strip()

        # IN operator
        if " IN " in cond.upper():
            field, values = cond.split(" IN ", 1)
            values = values.strip().strip("()")
            values = [v.strip().strip("'") for v in values.split(",")]
            return {
                "propertyName": field.strip(),
                "operator": "IN",
                "values": values
            }

        # Comparison operators
        ops = {
            ">=": "GTE",
            "<=": "LTE",
            "!=": "NEQ",
            "=": "EQ",
            ">": "GT",
            "<": "LT"
        }

        for symbol, op in ops.items():
            if symbol in cond:
                field, value = cond.split(symbol, 1)
                return {
                    "propertyName": field.strip(),
                    "operator": op,
                    "value": value.strip().strip("'")
                }

        raise ValueError(f"Unsupported condition: {cond}")
