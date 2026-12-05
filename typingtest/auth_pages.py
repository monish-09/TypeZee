import secrets
import time

from django.contrib.auth import login
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import RegexValidator, validate_email
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.template.loader import render_to_string
from django.utils.crypto import salted_hmac, constant_time_compare
from django.views.decorators.http import require_POST
from django import forms

OTP_LIFE = 600      # 10 minute
RESEND_GAP = 30     # second


class LoginForm(AuthenticationForm):
    """Username ya email, dono se login."""
    def clean_username(self):
        value = self.cleaned_data["username"].strip()
        if "@" in value:
            found = list(User.objects.filter(email__iexact=value)[:2])
            if len(found) == 1:
                return found[0].username
        return value


class Login(LoginView):
    template_name = "registration/login.html"
    authentication_form = LoginForm


class SignupForm(UserCreationForm):
    username = forms.CharField(validators=[RegexValidator(
        r"^[A-Za-z0-9_]{3,16}$", "3 to 16 characters: letters, numbers or _ only.")])
    email = forms.EmailField()

    class Meta:
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        del self.fields["password2"]      # prototype mein ek hi password box hai

    def clean_username(self):
        name = self.cleaned_data["username"]
        if User.objects.filter(username__iexact=name).exists():
            raise ValidationError("This username is already taken.")
        return name

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email already exists.")
        return email

    def _post_clean(self):
        # UserCreationForm password2 dhoondhta hai, isliye password1 yahan check hota hai
        forms.ModelForm._post_clean(self)
        password = self.cleaned_data.get("password1")
        if password:
            from django.contrib.auth.password_validation import validate_password
            try:
                validate_password(password, self.instance)
            except ValidationError as error:
                self.add_error("password1", error)

    def save(self, commit=True):
        user = User(username=self.cleaned_data["username"], email=self.cleaned_data["email"])
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


def signup(request):
    form = SignupForm(request.POST or None)
    verified = request.session.get("verified_email", "")
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["email"] != verified:
            form.add_error("email", "Please verify this email with the OTP first.")
        else:
            user = form.save()
            request.session.pop("verified_email", None)
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            return redirect("home")
    return render(request, "registration/signup.html", {"form": form, "verified": verified})


def digest(email, code):
    return salted_hmac("typezee-otp", f"{email}:{code}").hexdigest()


def fail(message, status=400):
    return JsonResponse({"ok": False, "error": message}, status=status)


@require_POST
def send_otp(request):
    email = request.POST.get("email", "").strip().lower()
    try:
        validate_email(email)
    except ValidationError:
        return fail("Enter a valid email address.")
    if User.objects.filter(email__iexact=email).exists():
        return fail("An account with this email already exists.")
    # Render proxy ke peeche REMOTE_ADDR user ka IP nahi hota
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    ip = forwarded.split(",")[0].strip() or request.META.get("REMOTE_ADDR", "")
    sent = cache.get_or_set(f"otp-ip:{ip}", 0, 3600)
    if sent >= 10:
        return fail("Too many codes requested. Try again later.", 429)
    if not cache.add(f"otp-wait:{email}", 1, RESEND_GAP):
        return fail("Please wait 30 seconds before asking again.", 429)
    code = f"{secrets.randbelow(10**6):06d}"
    try:
        send_mail("Your TypeZee code", f"Your TypeZee OTP is {code}. It is valid for 10 minutes.",
                  None, [email],
                  html_message=render_to_string("registration/otp_email.html", {"code": code}))
    except Exception:
        cache.delete(f"otp-wait:{email}")
        return fail("Could not send the email. Try again later.", 500)
    cache.set(f"otp-ip:{ip}", sent + 1, 3600)
    cache.set(f"otp-tries:{email}", 0, OTP_LIFE)
    request.session.pop("verified_email", None)
    request.session["otp"] = {"email": email, "hash": digest(email, code), "at": time.time()}
    return JsonResponse({"ok": True})


@require_POST
def verify_otp(request):
    data = request.session.get("otp")
    email = request.POST.get("email", "").strip().lower()
    if not data or data["email"] != email or time.time() - data["at"] > OTP_LIFE:
        return fail("Code expired. Send a new OTP.")
    try:
        tries = cache.incr(f"otp-tries:{email}")
    except ValueError:
        return fail("Code expired. Send a new OTP.")
    if tries > 5:
        return fail("Too many wrong attempts. Send a new OTP.", 429)
    if not constant_time_compare(digest(email, request.POST.get("code", "")), data["hash"]):
        return fail("Incorrect OTP. Try again.")
    request.session["verified_email"] = email
    del request.session["otp"]
    return JsonResponse({"ok": True})