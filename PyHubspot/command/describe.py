"""
Describe Command
================

Provides metadata for any HubSpot object or custom object.

Uses:
    GET /crm/v3/schemas/{objectType}

Returns:
    - Property names
    - Labels
    - Types
    - Field types
    - Read-only flags
    - Group names
"""

from PyHubspot.client import HubSpotClient

class Describe:
    def __init__(self):
        self.client = HubSpotClient()

    def describe(self, object_type):
        return self.client.request(
            "GET",
            f"/crm/v3/schemas/{object_type}"
        )
