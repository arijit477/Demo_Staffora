"""HTML-escaped notification template definitions, seeding, and safe rendering."""

import html
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.models import NotificationTemplate

DEFAULT_TEMPLATES: list[dict[str, Any]] = [
    {
        "code": "auth_welcome",
        "name": "Welcome to Staffora",
        "category": "security",
        "channel": "email",
        "subject_template": "Welcome to Staffora",
        "html_template": (
            "<p>Hello {recipient_name},</p>"
            "<p>Your Staffora account for <strong>{business_name}</strong> is ready.</p>"
            '<p><a href="{action_url}">Open Staffora</a></p>'
        ),
        "text_template": (
            "Hello {recipient_name}, your Staffora account for {business_name} is ready. "
            "{action_url}"
        ),
    },
    {
        "code": "compliance_reminder",
        "name": "Compliance Action Required",
        "category": "compliance",
        "channel": "email",
        "subject_template": "Staffora Compliance Reminder",
        "html_template": (
            "<p>Hello,</p>"
            "<p>A compliance item requires review in <strong>{business_name}</strong>: "
            "{summary}.</p>"
            "<p>Please sign in to review details securely: "
            '<a href="{action_url}">View Compliance</a></p>'
        ),
        "text_template": (
            "Compliance item requires review in {business_name}: {summary}. Open {action_url}"
        ),
    },
    {
        "code": "shift_published",
        "name": "Shift Published",
        "category": "workforce",
        "channel": "email",
        "subject_template": "New Shift Published on Your Rota",
        "html_template": (
            "<p>Hello {recipient_name},</p>"
            "<p>A shift has been published for you at <strong>{business_name}</strong> "
            "({window}).</p>"
            '<p><a href="{action_url}">View Schedule</a></p>'
        ),
        "text_template": "New shift published at {business_name} ({window}). View at {action_url}",
    },
    {
        "code": "shift_published_sms",
        "name": "Shift Published SMS",
        "category": "workforce",
        "channel": "sms",
        "subject_template": "Shift Published",
        "html_template": "Staffora: New shift published ({window}). View: {action_url}",
        "text_template": "Staffora: New shift published ({window}). View: {action_url}",
    },
    {
        "code": "leave_decision",
        "name": "Leave Request Decision",
        "category": "workforce",
        "channel": "email",
        "subject_template": "Your Leave Request Status Updated",
        "html_template": (
            "<p>Hello {recipient_name},</p>"
            "<p>Your leave request ({window}) has been <strong>{decision}</strong>.</p>"
            '<p><a href="{action_url}">View Leave</a></p>'
        ),
        "text_template": "Your leave request ({window}) has been {decision}. View: {action_url}",
    },
    {
        "code": "billing_status",
        "name": "Subscription Billing Update",
        "category": "billing",
        "channel": "email",
        "subject_template": "Staffora Billing Update",
        "html_template": (
            "<p>Hello,</p>"
            "<p>Billing update for <strong>{business_name}</strong>: {summary}.</p>"
            '<p><a href="{action_url}">Manage Billing</a></p>'
        ),
        "text_template": "Billing update for {business_name}: {summary}. Manage at {action_url}",
    },
]


class _SafeDict(dict[str, str]):
    def __missing__(self, key: str) -> str:
        return ""


def render_template_safely(
    template: NotificationTemplate, variables: dict[str, Any]
) -> tuple[str, str, str]:
    """Render subject, HTML (with HTML-escaped variables), and plain-text bodies."""
    raw_vars = {k: str(v or "") for k, v in variables.items()}
    escaped_vars = {k: html.escape(v, quote=True) for k, v in raw_vars.items()}

    subject = (
        template.subject_template.format_map(_SafeDict(raw_vars))
        .replace("\n", " ")
        .replace("\r", " ")
    )
    html_body = (
        '<div style="font-family:Arial,sans-serif;color:#0f172a;line-height:1.5">'
        + template.html_template.format_map(_SafeDict(escaped_vars))
        + "</div>"
    )
    text_body = template.text_template.format_map(_SafeDict(raw_vars))
    return subject, html_body, text_body


async def ensure_templates_seeded(db: AsyncSession) -> list[NotificationTemplate]:
    existing = {t.code: t for t in (await db.scalars(select(NotificationTemplate))).all()}
    created = False
    for spec in DEFAULT_TEMPLATES:
        if spec["code"] not in existing:
            tpl = NotificationTemplate(**spec)
            db.add(tpl)
            existing[spec["code"]] = tpl
            created = True
    if created:
        await db.flush()
    return list(existing.values())
