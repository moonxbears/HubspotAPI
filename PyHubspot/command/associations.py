"""
Associations Command
====================

Provides association creation functionality.

Uses:
    PUT /crm/v4/objects/{fromType}/{fromId}/associations/{toType}/{toId}/{associationType}

Supports:
    - Creating single associations
    - Future extension: batch associations
"""

from PyHubspot.client import HubSpotClient

class Associations:
    def __init__(self):
        self.client = HubSpotClient()

    def associate(self, from_type, from_id, to_type, to_id, assoc_type):
        return self.client.request(
            "PUT",
            f"/crm/v4/objects/{from_type}/{from_id}/associations/{to_type}/{to_id}/{assoc_type}"
        )
