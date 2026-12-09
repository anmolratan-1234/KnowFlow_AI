from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import update_last_login
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from apps.audit import services as audit
from common.exceptions import Unauthorized
from .serializers import ChangePasswordSerializer, LoginSerializer, RegisterSerializer, UserSerializer

User = get_user_model()

def _set_refresh_cookie(response, token):
    response.set_cookie(
        settings.REFRESH_COOKIE_NAME, token,
        max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
        httponly=True, secure=settings.REFRESH_COOKIE_SECURE,
        samesite=settings.REFRESH_COOKIE_SAMESITE, path=settings.REFRESH_COOKIE_PATH)

def _clear_refresh_cookie(response):
    response.delete_cookie(settings.REFRESH_COOKIE_NAME, path=settings.REFRESH_COOKIE_PATH,
                           samesite=settings.REFRESH_COOKIE_SAMESITE)

def _require_client_header(request):
    """Cookie-authenticated mutations need a custom header, which cross-site forms cannot send."""
    if request.headers.get("X-KnowFlow-Client") != settings.CLIENT_HEADER_VALUE:
        raise PermissionDenied("Missing client header.")

def _session_response(user, *, status_code=status.HTTP_200_OK):
    refresh = RefreshToken.for_user(user)
    response = Response({"access": str(refresh.access_token), "user": UserSerializer(user).data}, status=status_code)
    _set_refresh_cookie(response, str(refresh))
    return response

class _AuthView(APIView):
    authentication_classes = []  # a stale/invalid Bearer header must not break login/register
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

class RegisterView(_AuthView):
    def post(self, request):
        s = RegisterSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        user = User.objects.create_user(email=d["email"], password=d["password"], full_name=d.get("full_name", ""))
        audit.record(action="auth.registered", actor=user, resource_type="user", resource_id=user.id)
        return _session_response(user, status_code=status.HTTP_201_CREATED)

class LoginView(_AuthView):
    def post(self, request):
        s = LoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = authenticate(request, email=s.validated_data["email"].strip().lower(),
                            password=s.validated_data["password"])
        if user is None or not user.is_active:
            raise Unauthorized("Invalid email or password.")  # same message for every failure mode
        update_last_login(None, user)
        audit.record(action="auth.login", actor=user, resource_type="user", resource_id=user.id)
        return _session_response(user)

class RefreshView(_AuthView):
    def post(self, request):
        _require_client_header(request)
        token = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if not token:
            raise Unauthorized("No active session.")
        serializer = TokenRefreshSerializer(data={"refresh": token})
        try:
            serializer.is_valid(raise_exception=True)
        except (TokenError, ValidationError, AuthenticationFailed):  # invalid/expired/blacklisted/inactive
            raise Unauthorized("Session expired. Please sign in again.")
        data = serializer.validated_data
        response = Response({"access": data["access"]})
        if data.get("refresh"):  # rotation: old token is now blacklisted
            _set_refresh_cookie(response, data["refresh"])
        return response

class LogoutView(_AuthView):
    def post(self, request):
        _require_client_header(request)
        token = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if token:
            try:
                RefreshToken(token).blacklist()
            except TokenError:
                pass  # already invalid: logging out is idempotent
        response = Response(status=status.HTTP_204_NO_CONTENT)
        _clear_refresh_cookie(response)
        return response

class MeView(APIView):
    def _payload(self, user):
        from apps.organizations.models import Membership
        ms = Membership.objects.filter(user=user, status=Membership.Status.ACTIVE).select_related("organization")
        return {**UserSerializer(user).data,
                "memberships": [{"organization_id": m.organization_id, "name": m.organization.name,
                                 "slug": m.organization.slug, "role": m.role} for m in ms]}

    def get(self, request):
        return Response(self._payload(request.user))

    def patch(self, request):
        s = UserSerializer(request.user, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        return Response(self._payload(request.user))

class ChangePasswordView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError as DjangoValidationError
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
        s = ChangePasswordSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(s.validated_data["old_password"]):
            raise ValidationError({"old_password": "Incorrect password."})
        try:
            validate_password(s.validated_data["new_password"], user)
        except DjangoValidationError as e:
            raise ValidationError({"new_password": list(e.messages)})
        user.set_password(s.validated_data["new_password"])
        user.save(update_fields=["password"])
        for t in OutstandingToken.objects.filter(user=user):  # revoke every other session
            BlacklistedToken.objects.get_or_create(token=t)
        audit.record(action="auth.password_changed", actor=user, resource_type="user", resource_id=user.id)
        return _session_response(user)  # keep the current device signed in with a fresh session
