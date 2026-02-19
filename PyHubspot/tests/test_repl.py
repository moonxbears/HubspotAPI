from command.repl import start_repl
from command.query import Query
from command.query_engine import QueryEngine
from tests.helpers.mock_client import MockClient, load_fixture


def test_repl_executes_query(monkeypatch, capsys):
    """
    Simulate a single REPL execution by calling the parser + engine directly.
    """
    parser = Query()
    engine = QueryEngine()

    responses = {
        ("POST", "/crm/v3/objects/contacts/search"): load_fixture("sample_contacts.json")
    }
    engine.client = MockClient(responses)

    parsed = parser.parse("FROM contacts LIMIT 1")
    result = engine.execute(parsed)

    assert "results" in result
    assert len(result["results"]) >= 1
