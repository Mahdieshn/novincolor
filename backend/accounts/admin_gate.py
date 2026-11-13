"""Two-step gate in front of /admin/.

1. Step one is the normal site login (phone + OTP). Anyone who is not a signed-in staff user gets a plain
   404 for every /admin/ URL, so the panel is invisible to customers, crawlers and scanners.
2. Step two: a staff user must also type their password. That stamps the session with `admin_verified_at`,
   valid for ADMIN_GATE_MINUTES. After that the stamp expires and the password is asked again.

Wrong passwords are limited per session (ADMIN_GATE_MAX_FAILS within 15 minutes). The counter lives in the
session, so it works across gunicorn workers.

Turn the whole gate off for local work with ADMIN_GATE_ENABLED=False (Django's normal /admin/ login is then used).
"""

import time

from django.conf import settings
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.middleware.csrf import get_token
from django.utils.html import escape

STAMP = "admin_verified_at"
FAILS = "admin_gate_fails"
WINDOW_SECONDS = 15 * 60

PAGE = """<!doctype html>
<html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="robots" content="noindex">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>ورود به مدیریت</title>
<style>body{{font-family:Tahoma,sans-serif;background:#f4f4f5;display:grid;place-items:center;min-height:100vh;margin:0}}
form{{background:#fff;padding:2rem;border-radius:.75rem;width:min(22rem,90vw);box-shadow:0 2px 12px #0002}}
input,button{{width:100%;box-sizing:border-box;padding:.7rem;margin-top:.75rem;font-size:1rem}}
.err{{color:#b42318;margin:.5rem 0 0}}</style></head><body>
<form method="post"><h2>تأیید هویت مدیر</h2><p>{who}، برای ادامه رمز عبور خود را وارد کنید.</p>
<input type="hidden" name="csrfmiddlewaretoken" value="{csrf}">
<input type="password" name="password" autocomplete="current-password" autofocus required>
{error}<button type="submit">ادامه</button></form></body></html>"""


def _minutes():
    return getattr(settings, "ADMIN_GATE_MINUTES", 60)


def _max_fails():
    return getattr(settings, "ADMIN_GATE_MAX_FAILS", 5)


def is_verified(request):
    stamp = request.session.get(STAMP)
    return bool(stamp) and 0 <= time.time() - stamp < _minutes() * 60


class AdminGateMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        # Runs after CsrfViewMiddleware.process_view, so the password form is CSRF-protected.
        if not getattr(settings, "ADMIN_GATE_ENABLED", True) or not request.path.startswith("/admin/"):
            return None
        user = request.user
        if not (user.is_authenticated and user.is_staff and user.is_active):
            raise Http404
        if is_verified(request):
            return None
        return self.ask_password(request)

    def ask_password(self, request):
        now = time.time()
        fails = [t for t in request.session.get(FAILS, []) if now - t < WINDOW_SECONDS]
        locked = len(fails) >= _max_fails()
        error = ""
        if request.method == "POST" and "password" in request.POST:
            if locked:
                error = "تلاش‌های ناموفق زیاد بود. چند دقیقه بعد دوباره امتحان کنید."
            elif request.user.has_usable_password() and request.user.check_password(request.POST.get("password", "")):
                request.session.pop(FAILS, None)
                request.session.cycle_key()
                request.session[STAMP] = now
                return HttpResponseRedirect(request.get_full_path())
            else:
                fails.append(now)
                request.session[FAILS] = fails
                error = "رمز عبور درست نیست."
        elif locked:
            error = "تلاش‌های ناموفق زیاد بود. چند دقیقه بعد دوباره امتحان کنید."
        html = PAGE.format(
            who=escape(request.user.phone),
            csrf=escape(get_token(request)),
            error=f'<p class="err">{error}</p>' if error else "",
        )
        response = HttpResponse(html, status=429 if locked and request.method == "POST" else 200)
        response["Cache-Control"] = "no-store"
        return response
