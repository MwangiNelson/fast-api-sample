import json
from pathlib import Path

def load_permissions():
    """
    Loads permissions from the permissions.json configuration file.

    Returns:
        dict: A dictionary containing the permissions for each role.
    """
    permissions_path = Path(__file__).parent / "permissions.json"
    with open(permissions_path) as f:
        permissions = json.load(f)
    return permissions["roles"]
