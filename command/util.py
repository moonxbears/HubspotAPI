def flatten_properties(obj):
    row = {"id": obj["id"]}
    for k, v in obj.get("properties", {}).items():
        row[k] = v
    return row
