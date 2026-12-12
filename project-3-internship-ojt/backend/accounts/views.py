from django.contrib.auth import get_user_model
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .permissions import IsCoordinator
from .serializers import RegisterSerializer, UserSerializer

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """Coordinator-only account provisioning for interns and supervisors."""

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [IsCoordinator]


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class UserListView(generics.ListAPIView):
    serializer_class = UserSerializer
    search_fields = ("username", "first_name", "last_name", "email", "student_id")
    filterset_fields = ("role",)

    def get_queryset(self):
        user = self.request.user
        qs = User.objects.all().order_by("username")
        if user.is_coordinator:
            return qs
        if user.is_supervisor:
            return qs.filter(role=User.Role.INTERN)
        return qs.filter(id=user.id)


class CustomTokenObtainPairView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == status.HTTP_200_OK:
            username = request.data.get("username")
            try:
                user = User.objects.get(username=username)
                response.data["user"] = UserSerializer(user).data
            except User.DoesNotExist:
                pass
        return response
