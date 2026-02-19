from command.query_engine import QueryEngine
from command.query import Query
from tests.helpers.mock_client import MockClient, load_fixture


def test_search_basic_select(monkeypatch):
    parser = Query()
    engine = QueryEngine()

    # Mock client
    responses = {
        ("POST", "/crm/v3/objects/contacts/search"): load_fixture("sample_contacts.json")
    }
    engine.client = MockClient(responses)

    q = """
    FROM contacts
    SELECT firstname, lastname, email
    LIMIT 2
    """
    parsed = parser.parse(q)
    result = engine.execute(parsed)

    assert "results" in result
    assert len(result["results"]) == 2
    assert result["results"][0]["properties"]["firstname"] == "Justin"
