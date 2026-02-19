from command.associations import Associations
from tests.helpers.mock_client import MockClient


def test_associate():
    responses = {
        ("PUT", "/crm/v4/objects/contacts/1/associations/deals/10/contact_to_deal"): {
            "status": "ok"
        }
    }
    a = Associations()
    a.client = MockClient(responses)

    result = a.associate("contacts", "1", "deals", "10", "contact_to_deal")
    assert result["status"] == "ok"
