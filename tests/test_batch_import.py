from command.batch import HubSpotBatch
from tests.helpers.mock_client import MockClient
from pathlib import Path


def test_import_from_csv(tmp_path):
    csv_path = tmp_path / "contacts.csv"
    csv_path.write_text(
        "id,firstname,lastname,email\n"
        "1,Justin,Johnson,justin@example.com\n"
        ",New,Contact,new@example.com\n",
        encoding="utf-8"
    )

    def create_handler(method, path, params, data):
        return {"results": data["inputs"]}

    def update_handler(method, path, params, data):
        return {"results": data["inputs"]}

    responses = {
        ("POST", "/crm/v3/objects/contacts/batch/create"): create_handler,
        ("POST", "/crm/v3/objects/contacts/batch/update"): update_handler,
    }

    batch = HubSpotBatch()
    batch.client = MockClient(responses)

    result = batch.import_from_csv("contacts", str(csv_path), batch_size=2)
    assert result["created"] == 1
    assert result["updated"] == 1
