from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .channels import OTPChannel, OTPDeliveryError
from .models import OTP, User
from .phone import normalize_phone


class RecordingChannel(OTPChannel):
    name = "recording"
    sent = []

    def send(self, phone, code):
        self.sent.append((phone, code))


class FailingChannel(OTPChannel):
    name = "failing"

    def send(self, phone, code):
        raise OTPDeliveryError()


CHANNELS = {
    "recording": "accounts.tests.RecordingChannel",
    "failing": "accounts.tests.FailingChannel",
}


class PhoneTests(TestCase):
    def test_formats_are_unified(self):
        for raw in ["09123456789", "+989123456789", "00989123456789", "۰۹۱۲۳۴۵۶۷۸۹", "9123456789", "98 912 345 6789"]:
            self.assertEqual(normalize_phone(raw), "09123456789", raw)

    def test_invalid_numbers_are_rejected(self):
        for raw in ["12345", "0212345678", "0812345678901", ""]:
            with self.assertRaises(ValidationError):
                normalize_phone(raw)


@override_settings(OTP_CHANNELS=CHANNELS, OTP_DEFAULT_CHANNEL="recording")
class AuthApiTests(TestCase):
    phone = "09123456789"

    def setUp(self):
        RecordingChannel.sent.clear()
        self.client = APIClient(enforce_csrf_checks=True)
        self.client.get("/api/auth/csrf/")

    def post(self, path, data=None, client=None):
        client = client or self.client
        token = client.cookies["csrftoken"].value
        return client.post(path, data or {}, format="json", HTTP_X_CSRFTOKEN=token)

    def request_code(self, phone=None):
        response = self.post("/api/auth/otp/request/", {"phone": phone or self.phone})
        self.assertEqual(response.status_code, 200, response.content)
        return RecordingChannel.sent[-1][1]

    def test_login_creates_user_and_session(self):
        code = self.request_code()
        response = self.post("/api/auth/otp/verify/", {"phone": "+98 912 345 6789", "code": code})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(response.data["created"])
        user = User.objects.get(phone=self.phone)
        self.assertTrue(user.phone_verified)
        self.assertFalse(user.is_staff)
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["phone"], self.phone)
        self.assertEqual(self.client.session.get_expiry_age(), 60 * 60 * 24 * 30)

    def test_persian_digits_in_code_are_accepted(self):
        code = self.request_code()
        persian = code.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
        response = self.post("/api/auth/otp/verify/", {"phone": self.phone, "code": persian})
        self.assertEqual(response.status_code, 200, response.content)

    def test_code_is_stored_hashed_and_single_use(self):
        code = self.request_code()
        self.assertNotIn(code, OTP.objects.get().code_hash)
        self.assertEqual(self.post("/api/auth/otp/verify/", {"phone": self.phone, "code": code}).status_code, 200)
        again = self.post("/api/auth/otp/verify/", {"phone": self.phone, "code": code}, client=self.fresh_client())
        self.assertEqual(again.status_code, 400)

    def fresh_client(self):
        client = APIClient(enforce_csrf_checks=True)
        client.get("/api/auth/csrf/")
        return client

    def test_wrong_code_burns_the_code_after_max_attempts(self):
        code = self.request_code()
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            self.assertEqual(self.post("/api/auth/otp/verify/", {"phone": self.phone, "code": wrong}).status_code, 400)
        # Even the right code is refused now.
        self.assertEqual(self.post("/api/auth/otp/verify/", {"phone": self.phone, "code": code}).status_code, 400)
        self.assertFalse(User.objects.filter(phone=self.phone).exists())

    def test_expired_code_is_refused(self):
        code = self.request_code()
        OTP.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.post("/api/auth/otp/verify/", {"phone": self.phone, "code": code}).status_code, 400)

    def test_code_for_another_number_is_refused(self):
        code = self.request_code()
        response = self.post("/api/auth/otp/verify/", {"phone": "09120000000", "code": code})
        self.assertEqual(response.status_code, 400)

    def test_resend_cooldown(self):
        self.request_code()
        response = self.post("/api/auth/otp/request/", {"phone": self.phone})
        self.assertEqual(response.status_code, 429)
        self.assertGreater(response.data["retry_after"], 0)
        self.assertIn("Retry-After", response)

    @override_settings(OTP_RESEND_COOLDOWN=0, OTP_MAX_PER_PHONE_HOUR=3)
    def test_hourly_limit_per_phone(self):
        for _ in range(3):
            self.request_code()
        self.assertEqual(self.post("/api/auth/otp/request/", {"phone": self.phone}).status_code, 429)
        # Another number is unaffected.
        self.assertEqual(self.post("/api/auth/otp/request/", {"phone": "09121111111"}).status_code, 200)

    @override_settings(OTP_RESEND_COOLDOWN=0, OTP_MAX_PER_IP_HOUR=2)
    def test_hourly_limit_per_ip(self):
        self.request_code("09121111111")
        self.request_code("09122222222")
        self.assertEqual(self.post("/api/auth/otp/request/", {"phone": "09123333333"}).status_code, 429)

    def test_failed_delivery_does_not_start_cooldown(self):
        response = self.post("/api/auth/otp/request/", {"phone": self.phone, "channel": "failing"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(OTP.objects.count(), 0)
        self.request_code()

    def test_unknown_channel_is_refused(self):
        response = self.post("/api/auth/otp/request/", {"phone": self.phone, "channel": "carrier-pigeon"})
        self.assertEqual(response.status_code, 400)

    def test_invalid_phone_is_refused(self):
        self.assertEqual(self.post("/api/auth/otp/request/", {"phone": "123"}).status_code, 400)

    def test_guest_created_user_is_adopted_not_duplicated(self):
        guest = User.objects.create_user(self.phone, first_name="مهمان", last_name="خرید")
        self.assertFalse(guest.phone_verified)
        code = self.request_code()
        response = self.post("/api/auth/otp/verify/", {"phone": self.phone, "code": code})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["created"])
        self.assertEqual(User.objects.count(), 1)
        guest.refresh_from_db()
        self.assertTrue(guest.phone_verified)
        self.assertEqual(guest.first_name, "مهمان")

    def test_inactive_user_cannot_log_in(self):
        User.objects.create_user(self.phone, is_active=False)
        code = self.request_code()
        response = self.post("/api/auth/otp/verify/", {"phone": self.phone, "code": code})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_anonymous_post_without_csrf_token_is_refused(self):
        client = APIClient(enforce_csrf_checks=True)
        response = client.post("/api/auth/otp/request/", {"phone": self.phone}, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(RecordingChannel.sent, [])

    def test_me_requires_login(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_profile_update_and_logout(self):
        code = self.request_code()
        self.post("/api/auth/otp/verify/", {"phone": self.phone, "code": code})
        token = self.client.cookies["csrftoken"].value
        response = self.client.patch(
            "/api/auth/me/", {"first_name": "علی", "last_name": "رضایی", "phone": "09129999999"},
            format="json", HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.data["first_name"], "علی")
        self.assertEqual(response.data["phone"], self.phone)  # phone cannot be changed here
        self.assertEqual(self.post("/api/auth/logout/").status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_logout_requires_csrf_token(self):
        code = self.request_code()
        self.post("/api/auth/otp/verify/", {"phone": self.phone, "code": code})
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 403)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 200)

    def test_staff_flag_is_exposed(self):
        User.objects.create_superuser(self.phone, "pw-123456-xyz")
        code = self.request_code()
        response = self.post("/api/auth/otp/verify/", {"phone": self.phone, "code": code})
        self.assertTrue(response.data["user"]["is_staff"])


class AddressApiTests(TestCase):
    URL = "/api/auth/addresses/"

    def setUp(self):
        from core.models import City

        self.user = User.objects.create_user("09123456789")
        self.other = User.objects.create_user("09120000000")
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        tehran = City.objects.get(province__name="تهران", name="تهران")
        self.body = {"province": tehran.province_id, "city": tehran.id, "address": "خیابان آزادی", "postal_code": "1234567890"}
        self.other_city = City.objects.exclude(province=tehran.province).first()

    def test_requires_login(self):
        self.assertEqual(APIClient().get(self.URL).status_code, 401)

    def test_create_and_list_newest_first(self):
        self.assertEqual(self.client.post(self.URL, self.body, format="json").status_code, 201)
        self.client.post(self.URL, {**self.body, "address": "دوم"}, format="json")
        r = self.client.get(self.URL)
        self.assertEqual([a["address"] for a in r.json()], ["دوم", "خیابان آزادی"])
        self.assertEqual(r.json()[0]["city_name"], "تهران")

    def test_city_must_belong_to_province(self):
        r = self.client.post(self.URL, {**self.body, "city": self.other_city.id}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("city", r.json())

    def test_bad_postal_code(self):
        r = self.client.post(self.URL, {**self.body, "postal_code": "123"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_limit(self):
        for _ in range(10):
            self.assertEqual(self.client.post(self.URL, self.body, format="json").status_code, 201)
        self.assertEqual(self.client.post(self.URL, self.body, format="json").status_code, 400)

    def test_only_own_addresses(self):
        mine = self.client.post(self.URL, self.body, format="json").json()
        stranger = APIClient()
        stranger.force_authenticate(self.other)
        self.assertEqual(stranger.get(self.URL).json(), [])
        self.assertEqual(stranger.delete(f"{self.URL}{mine['id']}/").status_code, 404)
        self.assertEqual(stranger.patch(f"{self.URL}{mine['id']}/", {"address": "x"}, format="json").status_code, 404)

    def test_edit_and_delete(self):
        mine = self.client.post(self.URL, self.body, format="json").json()
        r = self.client.patch(f"{self.URL}{mine['id']}/", {"address": "جدید"}, format="json")
        self.assertEqual(r.json()["address"], "جدید")
        self.assertEqual(self.client.delete(f"{self.URL}{mine['id']}/").status_code, 204)
        self.assertEqual(self.client.get(self.URL).json(), [])
