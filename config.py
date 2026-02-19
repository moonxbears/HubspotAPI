API_KEY = None

try:
    with open("ClientKey", "r") as file:
        API_KEY = file.readline().strip()
except:
    pass

BASE_URL = "https://api.hubapi.com"
