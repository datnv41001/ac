"""The words the pages use for a person without a display name: app/static/staff-picker.js."""

ROLES = {"owner": "Chủ workspace", "admin": "Quản trị viên", "editor": "Biên tập viên", "viewer": "Người xem"}


def colleague(actor, role):
    """A member of the staff, as another member of the staff reads them."""
    return f"{ROLES[role]} · mã {actor['id'][-4:]}"


def outsider(actor):
    """The contact of a customer, as the staff reads the author of a record."""
    return f"Ngoài nhóm nhân viên · mã {actor['id'][-4:]}"
