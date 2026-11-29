from .services import is_admin, unread_count


def inbox_unread(request):
    user = getattr(request, 'user', None)
    if user is None or not user.is_authenticated:
        return {}
    return {'inbox_unread': unread_count(user), 'inbox_is_admin': is_admin(user)}
