import pytest
from app.utils.auth.permissions.permissions_loader import load_permissions

def test_load_permissions():
    """
    Test that `load_permissions` correctly loads and returns roles from the permissions.json file.
    """
    # Load permissions
    permissions = load_permissions()

    # Expected structure
    expected_roles = ["RegularUser", "Admin", "CorporateAdmin"]

    # Check if all expected roles are present
    assert set(expected_roles).issubset(set(permissions.keys())), "Roles missing in permissions"

    # Check permissions for a specific role
    assert "users" in permissions["Admin"], "Admin role should have user permissions"
    assert "read_own" in permissions["RegularUser"]["users"], "RegularUser should have 'read_own' permission"
