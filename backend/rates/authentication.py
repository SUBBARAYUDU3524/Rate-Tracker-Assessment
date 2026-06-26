from django.conf import settings
from rest_framework import authentication, exceptions


class TokenUser:
    is_authenticated = True

    def __str__(self) -> str:
        return "ingest-token-user"


class BearerTokenAuthentication(authentication.BaseAuthentication):
    keyword = "Bearer"

    def authenticate(self, request):
        header = authentication.get_authorization_header(request).decode("utf-8")
        if not header:
            return None
        parts = header.split()
        if len(parts) != 2 or parts[0] != self.keyword:
            raise exceptions.AuthenticationFailed("Invalid Authorization header. Use: Bearer <token>.")
        if parts[1] != settings.INGEST_BEARER_TOKEN:
            raise exceptions.AuthenticationFailed("Invalid bearer token.")
        return (TokenUser(), None)
