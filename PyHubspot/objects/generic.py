from client import HubSpotClient

class HubSpotObjects:
    def __init__(self):
        self.client = HubSpotClient()

    def get(self, object_type, limit=100, after=None, properties=None):
        params = {"limit": limit}
        if after:
            params["after"] = after
        if properties:
            params["properties"] = properties

        return self.client.request(
            "GET",
            f"/crm/v3/objects/{object_type}",
            params=params
        )

    def get_by_id(self, object_type, object_id, properties=None):
        params = {}
        if properties:
            params["properties"] = properties

        return self.client.request(
            "GET",
            f"/crm/v3/objects/{object_type}/{object_id}",
            params=params
        )

    def create(self, object_type, properties):
        data = {"properties": properties}
        return self.client.request(
            "POST",
            f"/crm/v3/objects/{object_type}",
            data=data
        )

    def update(self, object_type, object_id, properties):
        data = {"properties": properties}
        return self.client.request(
            "PATCH",
            f"/crm/v3/objects/{object_type}/{object_id}",
            data=data
        )

    def delete(self, object_type, object_id):
        return self.client.request(
            "DELETE",
            f"/crm/v3/objects/{object_type}/{object_id}"
        )

    def search(self, object_type, filters=None, sorts=None, limit=100, after=None):
        data = {
            "limit": limit,
        }

        if filters:
            data["filterGroups"] = [{"filters": filters}]
        if sorts:
            data["sorts"] = sorts
        if after:
            data["after"] = after

        return self.client.request(
            "POST",
            f"/crm/v3/objects/{object_type}/search",
            data=data
        )
