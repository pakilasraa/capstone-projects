from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from accounts.models import StudentProfile, User


class StudentProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentProfile
        fields = ["student_number", "program", "year_level", "contact_number"]


class StaffUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "role"]


class UserSerializer(serializers.ModelSerializer):
    student_profile = StudentProfileSerializer(read_only=True)
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "photo_url",
            "student_profile",
        ]

    def get_photo_url(self, user):
        if not user.avatar:
            return None
        request = self.context.get("request")
        url = user.avatar.url
        if request is not None:
            return request.build_absolute_uri(url)
        return url


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    password_confirm = serializers.CharField(write_only=True, style={"input_type": "password"})
    email = serializers.EmailField(required=False, allow_blank=True)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    student_number = serializers.CharField(max_length=32)
    program = serializers.CharField(max_length=120)
    year_level = serializers.CharField(max_length=32)
    contact_number = serializers.CharField(max_length=32)

    def validate_username(self, value):
        value = value.strip()
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("That username is already taken.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate_student_number(self, value):
        value = value.strip()
        if StudentProfile.objects.filter(student_number__iexact=value).exists():
            raise serializers.ValidationError("That student number is already registered.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError(
                {"password_confirm": "Passwords do not match."}
            )
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        profile_fields = {
            "student_number": validated_data.pop("student_number"),
            "program": validated_data.pop("program"),
            "year_level": validated_data.pop("year_level"),
            "contact_number": validated_data.pop("contact_number"),
        }
        password = validated_data.pop("password")
        with transaction.atomic():
            # Public registration is always a student. Staff accounts are created by an administrator.
            user = User.objects.create_user(
                role=User.Role.STUDENT,
                password=password,
                **validated_data,
            )
            StudentProfile.objects.create(user=user, **profile_fields)
        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate(self, attrs):
        from django.contrib.auth import authenticate

        user = authenticate(username=attrs["username"].strip(), password=attrs["password"])
        if user is None:
            raise serializers.ValidationError("Invalid username or password.")
        if not user.is_active:
            raise serializers.ValidationError("This account is inactive.")
        attrs["user"] = user
        return attrs
