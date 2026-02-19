"""
Objects Command
===============

Lists all CRM objects (standard + custom).

Uses:
    GET /crm/v3/schemas

Returns:
    - Object type
    - Labels
    - Fully qualified names
    - Custom object IDs
"""

from PyHubspot.client import HubSpotClient

class Objects:
    def __init__(self):
        self.client = HubSpotClient()

    def list_objects(self):
        return self.client.request(
            "GET",
            "/crm/v3/schemas"
        )
