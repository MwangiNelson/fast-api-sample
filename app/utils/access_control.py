from fastapi import HTTPException

def check_permission(user, action, resource):
    """
    Check if a user has permission to perform an action on a resource.

    Args:
        user (User): The user attempting the action.
        action (str): The action being attempted (e.g., 'create', 'read', 'update', 'delete').
        resource (str): The resource type (e.g., 'users', 'roles').

    Raises:
        HTTPException: If the user does not have the required permission.
    """
    permissions = user.role.permissions.get(resource, [])
    if action not in permissions:
        raise HTTPException(status_code=403, detail="Access Denied: Insufficient permissions.")
