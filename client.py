import os
import json
import requests

class HubSpotClient:
    def __init__(self):
        # Load your Personal Access Key from ClientKey file
        key_path = os.path.join(os.path.dirname(__file__), "ClientKey")
        with open(key_path, "r", encoding="utf-8") as f:
            self.token = f.read().strip()

        # Correct header for HubSpot Private App Token
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

        self.base_url = "https://api.hubapi.com"

    def request(self, method, path, params=None, data=None):
        url = f"{self.base_url}{path}"

        try:
            response = requests.request(
                method=method,
                url=url,
                headers=self.headers,
                params=params,
                json=data
            )
            response.raise_for_status()
            return response.json()

        except requests.HTTPError as e:
            print("HubSpot API Error:", response.text)
            raise
