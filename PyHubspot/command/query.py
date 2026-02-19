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
from PyHubspot.config import PAGINATION_QUERY_LIMIT
from PyHubspot.command.postfilter import PostFilterEngine
from PyHubspot.command.query_engine import QueryEngine

from PyHubspot.command.query_engine import QueryEngine
from PyHubspot.command.postfilter import PostFilterEngine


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
            "limit": PAGINATION_QUERY_LIMIT,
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

    def _tokenize_where(self, where_body: str):
        tokens = []
        i = 0
        s = where_body
        length = len(s)

        def is_ident_char(c):
            return c.isalnum() or c in "._"

        while i < length:
            c = s[i]

            if c.isspace():
                i += 1
                continue

            # Parentheses
            if c == "(":
                tokens.append(("LPAREN", "("))
                i += 1
                continue
            if c == ")":
                tokens.append(("RPAREN", ")"))
                i += 1
                continue

            # Comma
            if c == ",":
                tokens.append(("COMMA", ","))
                i += 1
                continue

            # String literals: '...' or "..."
            if c in ("'", '"'):
                quote = c
                i += 1
                start = i
                buf = []
                while i < length and s[i] != quote:
                    buf.append(s[i])
                    i += 1
                i += 1  # skip closing quote
                tokens.append(("STRING", "".join(buf)))
                continue

            # Operators: >=, <=, !=, =, >, <
            if s.startswith(">=", i):
                tokens.append(("OP", ">="))
                i += 2
                continue
            if s.startswith("<=", i):
                tokens.append(("OP", "<="))
                i += 2
                continue
            if s.startswith("!=", i):
                tokens.append(("OP", "!="))
                i += 2
                continue
            if c in "=><":
                tokens.append(("OP", c))
                i += 1
                continue

            # Identifiers / keywords / numbers
            if is_ident_char(c):
                start = i
                while i < length and is_ident_char(s[i]):
                    i += 1
                text = s[start:i]
                upper = text.upper()
                if upper == "AND":
                    tokens.append(("AND", "AND"))
                elif upper == "OR":
                    tokens.append(("OR", "OR"))
                elif upper == "IN":
                    tokens.append(("IN", "IN"))
                else:
                    tokens.append(("IDENT", text))
                continue

            # Fallback: treat as single char
            tokens.append(("CHAR", c))
            i += 1

        return tokens

    def _shunting_yard(self, tokens):
        """
        Convert infix tokens to RPN using shunting-yard.
        """
        output = []
        op_stack = []

        # Precedence: higher number = higher precedence
        precedence = {
            "IN": 3,
            "OP": 3,   # =, !=, >, <, >=, <=
            "AND": 2,
            "OR": 1,
        }

        def is_operator(tok):
            ttype, _ = tok
            return ttype in ("OP", "AND", "OR", "IN")

        for tok in tokens:
            ttype, tval = tok

            if ttype in ("IDENT", "STRING"):
                output.append(tok)

            elif ttype == "COMMA":
                # Commas are only meaningful inside IN lists; we keep them in output
                output.append(tok)

            elif ttype == "LPAREN":
                op_stack.append(tok)

            elif ttype == "RPAREN":
                while op_stack and op_stack[-1][0] != "LPAREN":
                    output.append(op_stack.pop())
                if op_stack and op_stack[-1][0] == "LPAREN":
                    op_stack.pop()  # discard '('

            elif is_operator(tok):
                while op_stack:
                    top = op_stack[-1]
                    if top[0] == "LPAREN":
                        break
                    # Compare precedence
                    top_prec = precedence.get(top[0], 0)
                    cur_prec = precedence.get(ttype, 0)
                    if top_prec >= cur_prec:
                        output.append(op_stack.pop())
                    else:
                        break
                op_stack.append(tok)

            else:
                # Unknown token type, just push to output
                output.append(tok)

        while op_stack:
            output.append(op_stack.pop())

        return output

    def _parse_where_advanced(self, where_body: str, DEBUG: bool = False):
        tokens = self._tokenize_where(where_body)
        rpn = self._shunting_yard(tokens)

        if DEBUG:
            print("WHERE TOKENS:", tokens)
            print("WHERE RPN:", rpn)

        return tokens, rpn
