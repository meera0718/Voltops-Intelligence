"""SMTP transactional email delivery & VoltOps-branded HTML templates."""
from __future__ import annotations

import html
import logging
import smtplib
from email.message import EmailMessage
from urllib.parse import urlencode

from app.core.config import get_settings

logger = logging.getLogger("voltops.email")


def is_smtp_configured() -> bool:
    settings = get_settings()
    return bool(settings.smtp_host.strip() and settings.smtp_from_email.strip())


def _render_branded_html(
    *,
    heading: str,
    greeting_name: str,
    intro: str,
    action_label: str | None = None,
    action_url: str | None = None,
    footer_note: str,
) -> str:
    safe_name = html.escape(greeting_name)
    safe_heading = html.escape(heading)
    safe_intro = html.escape(intro)
    safe_footer = html.escape(footer_note)
    cta_block = ""
    if action_label and action_url:
        safe_url = html.escape(action_url, quote=True)
        safe_lbl = html.escape(action_label)
        cta_block = f"""
        <div style="margin:26px 0;">
          <a href="{safe_url}"
             style="display:inline-block;background-color:#C1FF00;color:#050807;text-decoration:none;
                    font-weight:700;font-size:14px;padding:12px 24px;border-radius:8px;">
            {safe_lbl}
          </a>
        </div>
        <p style="font-size:12px;color:#5C7768;word-break:break-all;">
          Or paste this link into your browser: {safe_url}
        </p>
        """

    return f"""<!doctype html>
<html>
  <body style="margin:0;padding:24px;background-color:#F5EEDC;font-family:Arial,Helvetica,sans-serif;color:#174D36;">
    <div style="max-width:560px;margin:0 auto;background-color:#FCF9F3;border:1px solid #E9DFC8;border-radius:12px;overflow:hidden;">
      <div style="background-color:#174D36;padding:20px 28px;color:#F5EEDC;">
        <div style="font-size:18px;font-weight:800;letter-spacing:1px;">VOLTOPS <span style="color:#C1FF00;font-size:12px;letter-spacing:2px;">INTELLIGENCE</span></div>
        <div style="font-size:11px;color:#C4D6CC;margin-top:4px;">Dispatch smarter. Charge strategically. Optimize every kilowatt.</div>
      </div>
      <div style="padding:28px;">
        <h1 style="margin:0 0 12px 0;font-size:20px;color:#174D36;">{safe_heading}</h1>
        <p style="margin:0 0 14px 0;font-size:14px;line-height:1.5;">Hello {safe_name},</p>
        <p style="margin:0 0 14px 0;font-size:14px;line-height:1.6;color:#3A5E4B;">{safe_intro}</p>
        {cta_block}
        <hr style="border:none;border-top:1px solid #E9DFC8;margin:22px 0;" />
        <p style="margin:0;font-size:12px;color:#5C7768;line-height:1.5;">{safe_footer}</p>
      </div>
    </div>
  </body>
</html>"""


def send_email(*, to_email: str, subject: str, text_body: str, html_body: str) -> tuple[bool, str | None]:
    """Send an email over configured SMTP. Never silently claims success if unconfigured or rejected."""
    settings = get_settings()
    if not is_smtp_configured():
        return False, "SMTP email provider is not configured on the server."

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from_email
    msg["To"] = to_email
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    try:
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=10) as client:
                if settings.smtp_username:
                    client.login(settings.smtp_username, settings.smtp_password)
                client.send_message(msg)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as client:
                if settings.smtp_use_tls:
                    client.starttls()
                if settings.smtp_username:
                    client.login(settings.smtp_username, settings.smtp_password)
                client.send_message(msg)
        return True, None
    except Exception as exc:
        logger.warning("SMTP delivery failed (%s)", type(exc).__name__)
        return False, f"SMTP delivery error: {type(exc).__name__}"


def send_verification_email(*, to_email: str, full_name: str, raw_token: str, expire_hours: int) -> tuple[bool, str | None]:
    settings = get_settings()
    verify_url = f"{settings.frontend_base_url.rstrip('/')}/verify-email?{urlencode({'token': raw_token})}"
    text_body = (
        f"Hello {full_name},\n\n"
        f"Verify your VoltOps Intelligence workspace email using this single-use link (expires in {expire_hours} hours):\n"
        f"{verify_url}\n\n"
        "If you did not create this account, you can safely ignore this message.\n"
    )
    html_body = _render_branded_html(
        heading="Verify Your Email Address",
        greeting_name=full_name,
        intro="Please confirm your email address to activate your VoltOps Intelligence workspace access.",
        action_label="Verify Email Address",
        action_url=verify_url,
        footer_note=f"This single-use verification link expires in {expire_hours} hours.",
    )
    return send_email(
        to_email=to_email,
        subject="VoltOps Intelligence — Verify Your Email Address",
        text_body=text_body,
        html_body=html_body,
    )


def send_password_reset_email(*, to_email: str, full_name: str, raw_token: str, expire_minutes: int) -> tuple[bool, str | None]:
    settings = get_settings()
    reset_url = f"{settings.frontend_base_url.rstrip('/')}/reset-password?{urlencode({'token': raw_token})}"
    text_body = (
        f"Hello {full_name},\n\n"
        f"We received a request to reset your VoltOps Intelligence password. This single-use link expires in {expire_minutes} minutes:\n"
        f"{reset_url}\n\n"
        "If you did not request a password reset, no changes have been made to your account.\n"
    )
    html_body = _render_branded_html(
        heading="Reset Your Password",
        greeting_name=full_name,
        intro="Use the button below to choose a new password for your VoltOps Intelligence workspace.",
        action_label="Reset Password",
        action_url=reset_url,
        footer_note=f"For security, this link is single-use and expires in {expire_minutes} minutes. Existing sessions will be revoked on reset.",
    )
    return send_email(
        to_email=to_email,
        subject="VoltOps Intelligence — Password Reset Instructions",
        text_body=text_body,
        html_body=html_body,
    )


def send_registration_confirmation_email(*, to_email: str, full_name: str, organization_name: str) -> tuple[bool, str | None]:
    settings = get_settings()
    login_url = f"{settings.frontend_base_url.rstrip('/')}/login"
    text_body = (
        f"Hello {full_name},\n\n"
        f"Your VoltOps Intelligence account for '{organization_name}' is ready. Sign in at:\n"
        f"{login_url}\n"
    )
    html_body = _render_branded_html(
        heading="Welcome to VoltOps Intelligence",
        greeting_name=full_name,
        intro=f"Your workspace account for {organization_name} has been provisioned.",
        action_label="Sign In to VoltOps",
        action_url=login_url,
        footer_note="You received this confirmation because this email address was registered on VoltOps Intelligence.",
    )
    return send_email(
        to_email=to_email,
        subject="VoltOps Intelligence — Workspace Registration Confirmed",
        text_body=text_body,
        html_body=html_body,
    )
