from rest_framework.permissions import BasePermission


class IsStudent(BasePermission):
    message = "Only students can do this."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_student)


class IsRecordsStaff(BasePermission):
    """Records office personnel or an administrator."""

    message = "Only records staff can do this."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (user.is_records_personnel or user.is_administrator)
        )


class IsAdministrator(BasePermission):
    message = "Only an administrator can do this."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_administrator)
