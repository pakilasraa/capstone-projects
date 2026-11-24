from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.authtoken.models import Token
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User, validate_avatar
from accounts.permissions import IsAdministrator
from accounts.serializers import LoginSerializer, RegisterSerializer, StaffUserSerializer, UserSerializer


def _user_payload(request, user):
    return UserSerializer(user, context={"request": request}).data


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _created = Token.objects.get_or_create(user=user)
        return Response(
            {"token": token.key, "user": _user_payload(request, user)},
            status=201,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        token, _created = Token.objects.get_or_create(user=user)
        return Response({"token": token.key, "user": _user_payload(request, user)})


class LogoutView(APIView):
    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=204)


class MeView(APIView):
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        return Response(_user_payload(request, request.user))

    def post(self, request):
        """Upload or replace the signed-in user's profile photo."""
        uploaded = request.FILES.get("photo") or request.FILES.get("avatar")
        if uploaded is None:
            return Response({"detail": "Choose a profile photo to upload."}, status=400)
        try:
            validate_avatar(uploaded)
        except DjangoValidationError as exc:
            message = exc.messages[0] if getattr(exc, "messages", None) else str(exc)
            return Response({"detail": message}, status=400)
        user = request.user
        if user.avatar:
            user.avatar.delete(save=False)
        user.avatar = uploaded
        user.save(update_fields=["avatar"])
        return Response(_user_payload(request, user))

    def delete(self, request):
        user = request.user
        if user.avatar:
            user.avatar.delete(save=False)
            user.avatar = None
            user.save(update_fields=["avatar"])
        return Response(_user_payload(request, user))


class StaffListView(APIView):
    """Active records staff and administrators, for assignment."""

    permission_classes = [IsAdministrator]

    def get(self, request):
        staff = User.objects.filter(
            role__in=[User.Role.RECORDS_PERSONNEL, User.Role.ADMINISTRATOR],
            is_active=True,
        ).order_by("username")
        return Response(StaffUserSerializer(staff, many=True).data)
