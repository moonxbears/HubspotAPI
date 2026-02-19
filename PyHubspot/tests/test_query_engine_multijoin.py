from command.query import Query
from command.query_engine import QueryEngine
from tests.helpers.mock_client import MockClient, load_fixture


def test_multi_join_contacts_deals_tickets(monkeypatch):
    parser = Query()
    engine = QueryEngine()

    contacts_page = load_fixture("sample_contacts.json")
    assoc_contacts_deals = load_fixture("sample_join_associations.json")
    assoc_contacts_tickets = {
        "results": [
            {"from": {"id": "1"}, "to": [{"id": "100"}]},
            {"from": {"id": "2"}, "to": [{"id": "101"}]}
        ]
    }
    deals_batch = load_fixture("sample_deals_batch_read.json")
    tickets_batch = {
        "results": [
            {"id": "100", "properties": {"subject": "Ticket A"}},
            {"id": "101", "properties": {"subject": "Ticket B"}}
        ]
    }

    responses = {
        ("POST", "/crm/v3/objects/contacts/search"): contacts_page,
        ("POST", "/crm/v4/associations/contacts/deals/batch/read"): assoc_contacts_deals,
        ("POST", "/crm/v3/objects/deals/batch/read"): deals_batch,
        ("POST", "/crm/v4/associations/contacts/tickets/batch/read"): assoc_contacts_tickets,
        ("POST", "/crm/v3/objects/tickets/batch/read"): tickets_batch,
    }

    engine.client = MockClient(responses)

    q = """
    FROM contacts
    JOIN deals ON contact_to_deal
    JOIN tickets ON contact_to_ticket
    SELECT contacts.firstname, deals.amount, tickets.subject
    LIMIT 10
    """

    parsed = parser.parse(q)
    result = engine.execute(parsed)

    assert "results" in result
    rows = result["results"]
    assert len(rows) >= 3

    # Check fields from all three objects
    assert "contacts.firstname" in rows[0]
    assert "deals.amount" in rows[0]
    assert "tickets.subject" in rows[0]
