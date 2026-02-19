from command.describe import Describe
from tests.helpers.mock_client import MockClient


def test_describe_contacts():
    responses = {
        ("GET", "/crm/v3/schemas/contacts"): {
            "name": "contacts",
            "properties": [
                {"name": "firstname", "label": "First name"},
                {"name": "lastname", "label": "Last name"}
            ]
        }
    }
    d = Describe()
    d.client = MockClient(responses)

    result = d.describe("contacts")
    assert result["name"] == "contacts"
    assert len(result["properties"]) == 2
