from datetime import timedelta

from django.utils import timezone

from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from delivery_system.email import send_password_reset_email
from notifications.utils import send_notification

from .models import User, PasswordResetToken
from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    UserSerializer,
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer,
)


def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(request=RegisterSerializer, tags=["Authentication"])
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.save()
        tokens = get_tokens_for_user(user)

        # Welcome notification
        try:
            send_notification(
                user=user,
                title="Welcome to Delivery System",
                message="Your account has been created successfully.",
                notification_type="system",
            )
        except Exception as e:
            print(f"Failed to send registration notification: {e}")

        return Response(
            {
                "message": "Registration successful.",
                "user": UserSerializer(user).data,
                "tokens": tokens,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(request=LoginSerializer, tags=["Authentication"])
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        tokens = get_tokens_for_user(user)

        return Response(
            {
                "message": "Login successful.",
                "user": UserSerializer(user).data,
                "tokens": tokens,
            }
        )


class LogoutView(APIView):

    @extend_schema(tags=["Authentication"])
    def post(self, request):
        try:
            refresh_token = request.data.get("refresh")

            token = RefreshToken(refresh_token)
            token.blacklist()

            return Response({"message": "Logged out successfully."})

        except TokenError:
            return Response(
                {"error": "Invalid token."},
                status=status.HTTP_400_BAD_REQUEST,
            )


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    @extend_schema(tags=["Authentication"])
    def get_object(self):
        return self.request.user


class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=PasswordResetRequestSerializer,
        tags=["Authentication"],
    )
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            user = User.objects.get(
                email=serializer.validated_data["email"]
            )

            # Invalidate previous reset tokens
            user.reset_tokens.filter(
                is_used=False
            ).update(is_used=True)

            token = PasswordResetToken.objects.create(
                user=user
            )

            # Send email
            try:
                send_password_reset_email(
                    user=user,
                    token=token.token
                )
            except Exception as e:
                print(
                    f"Failed to send password reset email: {e}"
                )

            # Optional in-app notification
            try:
                send_notification(
                    user=user,
                    title="Password Reset Requested",
                    message="A password reset request was made for your account.",
                    notification_type="security",
                )
            except Exception as e:
                print(
                    f"Failed to send password reset notification: {e}"
                )

            return Response(
                {
                    "message": "Password reset instructions sent to your email."
                }
            )

        except User.DoesNotExist:
            # Don't reveal whether email exists
            return Response(
                {
                    "message": "If that email exists, a reset link has been sent."
                }
            )


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=PasswordResetConfirmSerializer,
        tags=["Authentication"],
    )
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            token_obj = PasswordResetToken.objects.get(
                token=serializer.validated_data["token"],
                is_used=False,
                created_at__gte=timezone.now()
                - timedelta(hours=1),
            )

            user = token_obj.user

            user.set_password(
                serializer.validated_data["new_password"]
            )
            user.save()

            token_obj.is_used = True
            token_obj.save()

            # Security notification
            try:
                send_notification(
                    user=user,
                    title="Password Changed",
                    message="Your password was changed successfully.",
                    notification_type="security",
                )
            except Exception as e:
                print(
                    f"Failed to send password change notification: {e}"
                )

            return Response(
                {
                    "message": "Password reset successful."
                }
            )

        except PasswordResetToken.DoesNotExist:
            return Response(
                {
                    "error": "Invalid or expired token."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )