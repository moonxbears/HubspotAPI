from command.objects import Objects
from tests.helpers.mock_client import MockClient


def test_list_objects():
    responses = {
        ("GET", "/crm/v3/schemas"): {
            "results": [
                {"name": "contacts"},
                {"name": "deals"}
            ]
        }
    }
    o = Objects()
    o.client = MockClient(responses)

    result = o.list_objects()
    assert len(result["results"]) == 2
