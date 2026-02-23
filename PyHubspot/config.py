API_KEY = None

try:
    with open("ClientKey", "r") as file:
        API_KEY = file.readline().strip()
except:
    pass

BASE_URL = "https://api.hubapi.com"
PAGINATION_QUERY_LIMIT = 200
PAGINATION_BATCH_LIMIT = 100
DEBUGGER_MODE = True