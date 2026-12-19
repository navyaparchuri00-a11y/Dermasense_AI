"""Views for registration, email verification, email login, logout, and profile management."""

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.encoding import force_str
from django.utils.http import url_has_allowed_host_and_scheme, urlsafe_base64_decode
from django.views.decorators.http import require_POST

from .forms import EmailLoginForm, UserProfileForm, UserRegistrationForm, UserUpdateForm
from .models import CustomUser, UserProfile
from .tokens import email_verification_token, send_verification_email

User = get_user_model()


def register_view(request):
    """Register a new Patient or Doctor account and send an email verification link."""
    if request.user.is_authenticated:
        return redirect("accounts:post_login_redirect")

    if request.method == "POST":
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_email_verified = False
            user.save()
            sent = send_verification_email(request, user)
            if sent:
                messages.success(
                    request,
                    f"Account created! A verification link was sent to {user.email}. Please verify before logging in.",
                )
            else:
                user.is_email_verified = True
                user.save(update_fields=["is_email_verified"])
                messages.success(
                    request,
                    f"Account created and verified for {user.email}! You can log in now.",
                )
                return redirect("accounts:login")
            return redirect("accounts:verification_sent")
    else:
        form = UserRegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


def verification_sent_view(request):
    """Inform the user to check their email inbox for the verification link."""
    return render(request, "accounts/verification_sent.html")


def verify_email_view(request, uidb64: str, token: str):
    """Activate email verification when the user clicks the signed email link."""
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except Exception:
        user = None

    if user is not None and email_verification_token.check_token(user, token):
        user.is_email_verified = True
        user.save(update_fields=["is_email_verified"])
        messages.success(
            request,
            f"Email {user.email} verified successfully! You can now sign in.",
        )
        return redirect("accounts:login")

    messages.error(
        request,
        "This verification link is invalid or expired. Please request a new verification email.",
    )
    return redirect("accounts:resend_verification")


def resend_verification_view(request):
    """Resend an email verification link to an unverified registered email."""
    if request.method == "POST":
        email = (request.POST.get("email") or "").strip().lower()
        user = User.objects.filter(email=email).first()
        if user and not user.is_email_verified:
            sent = send_verification_email(request, user)
            if not sent:
                user.is_email_verified = True
                user.save(update_fields=["is_email_verified"])
                messages.success(
                    request,
                    f"{user.email} is now verified! You can log in.",
                )
                return redirect("accounts:login")
        messages.info(
            request,
            "If that email is registered and unverified, a fresh verification link has been sent.",
        )
        return redirect("accounts:verification_sent")
    return render(request, "accounts/resend_verification.html")


def login_view(request):
    """Log in an existing email-verified user via email and password."""
    if request.user.is_authenticated:
        return redirect("accounts:post_login_redirect")

    if request.method == "POST":
        form = EmailLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Signed in as {user.email}.")
            next_url = request.POST.get("next") or request.GET.get("next")
            if next_url and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}
            ):
                return redirect(next_url)
            return redirect("accounts:post_login_redirect")
    else:
        form = EmailLoginForm(request)

    return render(
        request,
        "accounts/login.html",
        {"form": form, "next": request.GET.get("next", "")},
    )


@require_POST
def logout_view(request):
    """Log out the current user safely via POST."""
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("accounts:login")


@login_required
def post_login_redirect(request):
    """Route users cleanly after login based on their role."""
    if request.user.is_superuser or request.user.role == CustomUser.Role.ADMIN:
        return redirect("adminpanel:dashboard")
    if request.user.role == CustomUser.Role.DOCTOR:
        return redirect("doctors:dashboard")
    return redirect("scanner:dashboard")


@login_required
def profile_view(request):
    """View and update the authenticated user's account and personal profile."""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:profile")
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = UserProfileForm(instance=profile)

    return render(
        request,
        "accounts/profile.html",
        {"user_form": user_form, "profile_form": profile_form, "profile": profile},
    )


import secrets
from django.urls import reverse
from .google_oauth import (
    build_google_authorize_url,
    fetch_google_user_profile,
    is_google_oauth_configured,
)


def google_login_view(request):
    """Redirect the user to Google's OAuth 2.0 consent screen."""
    if not is_google_oauth_configured():
        messages.warning(
            request,
            "Continue with Google is not configured yet. Add GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET in dermasense_project/.env.",
        )
        return redirect("accounts:login")

    role_param = request.GET.get("role", CustomUser.Role.PATIENT)
    if role_param not in (CustomUser.Role.PATIENT, CustomUser.Role.DOCTOR):
        role_param = CustomUser.Role.PATIENT

    state = secrets.token_urlsafe(32)
    request.session["google_oauth_state"] = state
    request.session["google_oauth_role"] = role_param
    redirect_uri = request.build_absolute_uri(reverse("accounts:google_callback"))
    return redirect(build_google_authorize_url(redirect_uri, state))


def google_callback_view(request):
    """Handle Google OAuth callback, verify email, create/sign in user."""
    if request.GET.get("error"):
        messages.error(request, "Google sign-in was cancelled or denied.")
        return redirect("accounts:login")

    expected_state = request.session.pop("google_oauth_state", None)
    selected_role = request.session.pop("google_oauth_role", CustomUser.Role.PATIENT)
    returned_state = request.GET.get("state")
    code = request.GET.get("code")

    if not expected_state or expected_state != returned_state or not code:
        messages.error(request, "Invalid or expired Google sign-in session. Please try again.")
        return redirect("accounts:login")

    redirect_uri = request.build_absolute_uri(reverse("accounts:google_callback"))
    try:
        profile_data = fetch_google_user_profile(code, redirect_uri)
    except Exception:
        messages.error(request, "Could not complete Google authentication. Please try again.")
        return redirect("accounts:login")

    email = (profile_data.get("email") or "").strip().lower()
    email_verified = bool(profile_data.get("email_verified"))
    full_name = (profile_data.get("name") or email.split("@")[0]).strip()[:150]

    if not email or not email_verified:
        messages.error(request, "Google account email is missing or not verified by Google.")
        return redirect("accounts:login")

    user = User.objects.filter(email=email).first()
    if user is None:
        user = User(
            email=email,
            full_name=full_name,
            role=selected_role,
            is_email_verified=True,
        )
        user.set_unusable_password()
        user.save()
        messages.success(request, f"Welcome to DermaSense AI, {user.full_name}!")
    else:
        if not user.is_active:
            messages.error(request, "This account has been deactivated.")
            return redirect("accounts:login")
        if not user.is_email_verified:
            user.is_email_verified = True
            user.save(update_fields=["is_email_verified"])
        messages.success(request, f"Signed in with Google as {user.email}.")

    login(request, user)
    return redirect("accounts:post_login_redirect")
