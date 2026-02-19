from command.query_engine import QueryEngine
from command.query import Query
from tests.helpers.mock_client import MockClient, load_fixture


def test_join_contacts_deals(monkeypatch):
    parser = Query()
    engine = QueryEngine()

    contacts_page = load_fixture("sample_contacts.json")
    assoc_data = load_fixture("sample_join_associations.json")
    deals_batch = load_fixture("sample_deals_batch_read.json")

    responses = {
        ("POST", "/crm/v3/objects/contacts/search"): contacts_page,
        ("POST", "/crm/v4/associations/contacts/deals/batch/read"): assoc_data,
        ("POST", "/crm/v3/objects/deals/batch/read"): deals_batch,
    }
    engine.client = MockClient(responses)

    q = """
    FROM contacts
    JOIN deals ON contact_to_deal
    SELECT contacts.firstname, deals.amount
    LIMIT 10
    """
    parsed = parser.parse(q)
    result = engine.execute(parsed)

    assert "results" in result
    rows = result["results"]
    assert len(rows) >= 3
    assert "contacts.firstname" in rows[0]
    assert "deals.amount" in rows[0]
