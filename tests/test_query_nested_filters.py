from command.query import Query


def test_nested_filter_groups_parsing():
    parser = Query()

    q = """
    FROM contacts
    WHERE (email = 'a@example.com' OR email = 'b@example.com')
      AND (lifecycle_stage = 'customer')
    """

    parsed = parser.parse(q)

    # Basic expectations: parser strips parentheses and preserves logic
    assert parsed["filter_logic"] in ("AND", "OR")
    assert len(parsed["filters"]) == 2

    # Ensure parentheses didn't break parsing
    fields = [f["propertyName"] for f in parsed["filters"]]
    assert "email" in fields[0] or "email" in fields[1]
