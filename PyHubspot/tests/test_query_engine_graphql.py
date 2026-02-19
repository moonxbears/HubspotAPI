import json
from command.query_engine import QueryEngine
from command.query import Query
from tests.helpers.mock_client import MockClient, load_fixture
import requests


class DummyResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code
        self.text = json.dumps(payload)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(self.text)

    def json(self):
        return self._payload


def test_graphql_execution(monkeypatch):
    parser = Query()
    engine = QueryEngine()
    engine.client = MockClient()  # only for headers

    gql_payload = load_fixture("sample_graphql_response.json")

    def fake_post(url, headers=None, json=None):
        return DummyResponse(gql_payload)

    monkeypatch.setattr("command.query_engine.requests.post", fake_post)

    q = """
    GRAPHQL {
      CRM {
        contact(uniqueIdentifier: "id", uniqueIdentifierValue: "123") {
          firstname
          lastname
          email
        }
      }
    }
    """
    parsed = parser.parse(q)
    result = engine.execute(parsed)

    assert "data" in result
    assert result["data"]["CRM"]["contact"]["firstname"] == "Justin"
