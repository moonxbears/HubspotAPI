from command.query import Query
from command.query_engine import QueryEngine
from tests.helpers.mock_client import MockClient, load_fixture


def test_secondary_where_filter(monkeypatch):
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
    WHERE deals.amount > 15000
    """

    parsed = parser.parse(q)
    result = engine.execute(parsed)

    rows = result["results"]

    # Only deals with amount > 15000 should remain
    assert all(float(r["deals.amount"]) > 15000 for r in rows)
