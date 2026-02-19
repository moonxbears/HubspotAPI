from PyHubspot.client import HubSpotClient

class Metadata:
    """
    Provides describe() and schema() functionality for HubSpot objects.
    Wraps the official HubSpot CRM v3 schema API.
    """

    def __init__(self):
        self.client = HubSpotClient()

    def describe(self, object_type: str):
        """
        Returns high-level metadata for a HubSpot object type.
        """
        return self.client.request(
            "GET",
            f"/crm/v3/schemas/{object_type}"
        )

    def schema(self, object_type: str):
        """
        Returns the full schema for a HubSpot object type.
        """
        return self.client.request(
            "GET",
            f"/crm/v3/schemas/{object_type}"
        )
