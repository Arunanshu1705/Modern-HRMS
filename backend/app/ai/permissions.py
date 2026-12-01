from app.ai.intents import Intent

# Intents only HR may use; everything else is open to both roles.
ADMIN_ONLY = {
    Intent.NAVIGATE_EMPLOYEES,
    Intent.NAVIGATE_REPORTS,
    Intent.SEARCH_EMPLOYEES,
    Intent.VIEW_EMPLOYEE,
    Intent.APPROVE_LEAVE,
    Intent.REJECT_LEAVE,
    Intent.CREATE_ANNOUNCEMENT,
    Intent.MANAGE_HOLIDAY,
    Intent.GENERATE_REPORT,
}


def has_permission(user_role: str, intent: Intent) -> bool:
    """Check if a user role has permission for a specific intent."""
    if user_role == "admin":
        return True
    return user_role == "employee" and intent not in ADMIN_ONLY


def get_allowed_intents(user_role: str) -> list:
    """Get all allowed intents for a user role."""
    return [intent for intent in Intent if has_permission(user_role, intent)]
