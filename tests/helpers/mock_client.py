import json
from pathlib import Path


class MockClient:
    """
    Simple mock replacement for HubSpotClient used in tests.

    - `responses` is a dict keyed by (method, path) -> response payload.
    - You can override per-test to simulate different scenarios.
    """

    def __init__(self, responses=None):
        self.responses = responses or {}
        self.headers = {"Authorization": "Bearer test-key"}

    def request(self, method, path, params=None, data=None):
        key = (method.upper(), path)
        if key not in self.responses:
            raise AssertionError(f"No mock response configured for {key}")

        resp = self.responses[key]
        # Allow callable for dynamic behavior
        if callable(resp):
            return resp(method, path, params, data)
        return resp


def load_fixture(name: str):
    """
    Load a JSON fixture from tests/fixtures.
    """
    base = Path(__file__).resolve().parent.parent / "fixtures"
    with open(base / name, "r", encoding="utf-8") as f:
        return json.load(f)
