import re
from fnmatch import fnmatch

class PostFilterEngine:
    def __init__(self, like=None, ilike=None, regex=None, py=None, expr=None):
        self.like_filters = like or []
        self.ilike_filters = ilike or []
        self.regex_filters = regex or []
        self.py_filters = py or []
        self.expr_filters = expr or []

    # ---------------------------------------------------------
    # LIKE → convert SQL wildcards to Python regex
    # ---------------------------------------------------------
    def _like_to_regex(self, pattern):
        pattern = pattern.replace("%", ".*").replace("_", ".")
        return f"^{pattern}$"

    # ---------------------------------------------------------
    # Parse "field=pattern" into (field, pattern)
    # ---------------------------------------------------------
    def _split_filter(self, f):
        if "=" not in f:
            raise ValueError(f"Invalid filter: {f}. Expected format field=value")
        field, value = f.split("=", 1)
        return field.strip(), value.strip()

    # ---------------------------------------------------------
    # Evaluate LIKE
    # ---------------------------------------------------------
    def _apply_like(self, row):
        for f in self.like_filters:
            field, pattern = self._split_filter(f)
            regex = self._like_to_regex(pattern)
            value = str(row.get(field, "") or "")
            if not re.match(regex, value):
                return False
        return True

    # ---------------------------------------------------------
    # Evaluate ILIKE
    # ---------------------------------------------------------
    def _apply_ilike(self, row):
        for f in self.ilike_filters:
            field, pattern = self._split_filter(f)
            regex = self._like_to_regex(pattern)
            value = str(row.get(field, "") or "").lower()
            if not re.match(regex.lower(), value):
                return False
        return True

    # ---------------------------------------------------------
    # Evaluate REGEX
    # ---------------------------------------------------------
    def _apply_regex(self, row):
        for f in self.regex_filters:
            field, pattern = self._split_filter(f)
            value = str(row.get(field, "") or "")
            if not re.search(pattern, value):
                return False
        return True

    # ---------------------------------------------------------
    # Evaluate Python expressions
    # ---------------------------------------------------------
    def _apply_py(self, row):
        for expr in self.py_filters:
            try:
                if not eval(expr, {}, row):
                    return False
            except Exception:
                return False
        return True

    # ---------------------------------------------------------
    # Evaluate boolean expression DSL
    # Example: "firstname ILIKE '%jo%' AND email REGEX '.*gmail.*'"
    # ---------------------------------------------------------
    def _apply_expr(self, row):
        for expr in self.expr_filters:
            # Replace field names with row["field"]
            safe_expr = expr
            for key in row.keys():
                safe_expr = safe_expr.replace(key, f"row.get('{key}')")

            try:
                if not eval(safe_expr, {"re": re}, {"row": row}):
                    return False
            except Exception:
                return False
        return True

    # ---------------------------------------------------------
    # Main entry point
    # ---------------------------------------------------------
    def apply(self, rows):
        filtered = []
        for row in rows:
            if (
                self._apply_like(row)
                and self._apply_ilike(row)
                and self._apply_regex(row)
                and self._apply_py(row)
                and self._apply_expr(row)
            ):
                filtered.append(row)
        return filtered
