from client import HubSpotClient

hs = HubSpotClient()

def get_contacts(limit=10):
    return hs.request(
        "GET",
        "/crm/v3/objects/contacts",
        params={"limit": limit}
    )

def create_contact(email, firstname=None, lastname=None):
    data = {
        "properties": {
            "email": email,
            "firstname": firstname,
            "lastname": lastname
        }
    }
    return hs.request("POST", "/crm/v3/objects/contacts", data=data)
