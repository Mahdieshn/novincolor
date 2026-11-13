from drf_spectacular.extensions import OpenApiAuthenticationExtension


class CsrfSessionScheme(OpenApiAuthenticationExtension):
    target_class = "accounts.authentication.CsrfSessionAuthentication"
    name = "sessionCookie"

    def get_security_definition(self, auto_schema):
        return {
            "type": "apiKey",
            "in": "cookie",
            "name": "sessionid",
            "description": (
                "Session cookie set by POST /api/auth/otp/verify/. Unsafe methods (POST/PATCH/DELETE) "
                "must also send the csrftoken cookie value in the X-CSRFToken header."
            ),
        }
