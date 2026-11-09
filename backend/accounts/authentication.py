from rest_framework.authentication import SessionAuthentication


class CsrfSessionAuthentication(SessionAuthentication):
    """Session auth that enforces CSRF for anonymous unsafe requests too.

    DRF only checks CSRF once a user is authenticated, which would leave the
    login endpoints open to cross-site requests.
    """

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is None:
            self.enforce_csrf(request)
        return result

    def authenticate_header(self, request):
        # Makes DRF answer 401 (not 403) to anonymous requests.
        return "Session"
