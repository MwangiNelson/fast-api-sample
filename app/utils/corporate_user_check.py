def can_manage_user(corporate_admin, user):
    """
    Check if a corporate admin has the right to manage a specific user.

    Args:
        corporate_admin (User): The corporate admin user performing the action.
        user (User): The user being managed.

    Returns:
        bool: True if the corporate admin can manage the user, otherwise False.
    """
    return corporate_admin.corporate_id == user.corporate_id
