from command.batch import HubSpotBatch
from tests.helpers.mock_client import MockClient, load_fixture
from pathlib import Path
import csv


def test_export_to_csv(tmp_path):
    first_page = load_fixture("sample_contacts.json")
    second_page = load_fixture("sample_contacts_page2.json")

    def search_handler(method, path, params, data):
        after = params.get("after")
        if after is None:
            return first_page
        else:
            return second_page

    responses = {
        ("GET", "/crm/v3/objects/contacts"): search_handler
    }

    batch = HubSpotBatch()
    batch.client = MockClient(responses)

    csv_path = tmp_path / "contacts.csv"
    result = batch.export_to_csv("contacts", str(csv_path), batch_size=2)

    assert result["exported"] == 3
    assert csv_path.exists()

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        assert len(rows) == 3
