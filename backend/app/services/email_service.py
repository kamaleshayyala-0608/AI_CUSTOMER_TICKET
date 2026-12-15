"""Email service for sending notifications via SMTP."""
import logging
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, List

from app.core.config import settings

logger = logging.getLogger("css.email")


class EmailService:
    """SMTP-based email service for sending notifications."""

    def __init__(self):
        self.host = settings.SMTP_HOST
        self.port = settings.SMTP_PORT
        self.username = settings.SMTP_USERNAME
        self.password = settings.SMTP_PASSWORD
        self.sender_email = settings.SMTP_SENDER_EMAIL
        self.sender_name = settings.SMTP_SENDER_NAME
        self.use_tls = settings.SMTP_USE_TLS

    def is_configured(self) -> bool:
        """Check if SMTP is properly configured."""
        return all([self.host, self.port, self.username, self.password, self.sender_email])

    def send_email(
        self,
        to_emails: List[str],
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
    ) -> bool:
        """Send an email via SMTP.

        Args:
            to_emails: List of recipient email addresses.
            subject: Email subject line.
            html_content: HTML version of the email body.
            text_content: Plain text version (optional, generated from HTML if not provided).

        Returns:
            True if email was sent successfully, False otherwise.
        """
        if not self.is_configured():
            logger.warning("SMTP not configured; skipping email send")
            return False

        if not to_emails:
            logger.warning("No recipient emails provided; skipping email send")
            return False

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{self.sender_name} <{self.sender_email}>"
            msg["To"] = ", ".join(to_emails)

            if text_content is None:
                text_content = self._html_to_text(html_content)

            msg.attach(MIMEText(text_content, "plain"))
            msg.attach(MIMEText(html_content, "html"))

            context = ssl.create_default_context()

            if self.use_tls:
                with smtplib.SMTP(self.host, self.port) as server:
                    server.starttls(context=context)
                    server.login(self.username, self.password)
                    server.send_message(msg)
            else:
                with smtplib.SMTP_SSL(self.host, self.port, context=context) as server:
                    server.login(self.username, self.password)
                    server.send_message(msg)

            logger.info(f"Email sent successfully to {to_emails}: {subject}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email to {to_emails}: {e}")
            return False

    def _html_to_text(self, html: str) -> str:
        """Convert HTML to plain text (basic implementation)."""
        import re
        text = re.sub(r"<[^>]+>", "", html)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    def send_ticket_created(self, to_emails: List[str], ticket, customer, manager_url: str) -> bool:
        """Send new ticket creation notification."""
        subject = f"New Support Ticket Created – {ticket.ticket_number}"
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2563eb;">New Support Ticket Created</h2>
                <p>A new support ticket has been created and requires your attention.</p>

                <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Ticket ID:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.ticket_number}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Customer:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{customer.name} ({customer.email})</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Subject:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.subject}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Category:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.category.name if ticket.category else 'N/A'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Priority:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.priority.name if ticket.priority else 'N/A'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Created:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.created_at.strftime('%Y-%m-%d %H:%M UTC') if ticket.created_at else 'N/A'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Status:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.status.name if ticket.status else 'NEW'}</td></tr>
                </table>

                <p style="margin: 20px 0;">
                    <a href="{manager_url}" style="background-color: #2563eb; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; display: inline-block;">
                        View Ticket in Manager Dashboard
                    </a>
                </p>

                <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                <p style="font-size: 12px; color: #888;">This is an automated notification from the Customer Support System.</p>
            </div>
        </body>
        </html>
        """
        return self.send_email(to_emails, subject, html)

    def send_ticket_assigned(self, to_emails: List[str], ticket, agent, customer, assigned_by_name: str, agent_url: str) -> bool:
        """Send ticket assigned to agent notification."""
        subject = f"New Ticket Assigned to You – {ticket.ticket_number}"
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #7c3aed;">New Ticket Assigned</h2>
                <p>You have been assigned a new support ticket.</p>

                <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Ticket ID:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.ticket_number}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Customer:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{customer.name} ({customer.email})</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Subject:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.subject}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Category:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.category.name if ticket.category else 'N/A'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Priority:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.priority.name if ticket.priority else 'N/A'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Assigned by:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{assigned_by_name}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Assigned at:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.assigned_at.strftime('%Y-%m-%d %H:%M UTC') if hasattr(ticket, 'assigned_at') and ticket.assigned_at else 'N/A'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Status:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.status.name if ticket.status else 'ASSIGNED'}</td></tr>
                </table>

                <p style="margin: 20px 0;">
                    <a href="{agent_url}" style="background-color: #7c3aed; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; display: inline-block;">
                        View Ticket in Agent Dashboard
                    </a>
                </p>

                <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                <p style="font-size: 12px; color: #888;">This is an automated notification from the Customer Support System.</p>
            </div>
        </body>
        </html>
        """
        return self.send_email(to_emails, subject, html)

    def send_ticket_reassigned(self, to_emails: List[str], ticket, agent, previous_agent_name: str, agent_url: str) -> bool:
        """Send ticket reassigned notification."""
        subject = f"Ticket Reassigned to You – {ticket.ticket_number}"
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #7c3aed;">Ticket Reassigned</h2>
                <p>A ticket has been reassigned to you (previously assigned to {previous_agent_name}).</p>

                <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Ticket ID:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.ticket_number}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Subject:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.subject}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Priority:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.priority.name if ticket.priority else 'N/A'}</td></tr>
                </table>

                <p style="margin: 20px 0;">
                    <a href="{agent_url}" style="background-color: #7c3aed; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; display: inline-block;">
                        View Ticket in Agent Dashboard
                    </a>
                </p>

                <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                <p style="font-size: 12px; color: #888;">This is an automated notification from the Customer Support System.</p>
            </div>
        </body>
        </html>
        """
        return self.send_email(to_emails, subject, html)

    def send_sla_approaching(self, to_emails: List[str], ticket, agent, interval_hours: int, manager_url: str) -> bool:
        """Send SLA deadline approaching notification."""
        sla_record = getattr(ticket, 'sla_record', None)
        deadline = sla_record.resolution_deadline if sla_record else None
        remaining = ""
        if deadline:
            from datetime import datetime, timezone
            diff = deadline - datetime.now(timezone.utc)
            hours = int(diff.total_seconds() / 3600)
            remaining = f"{hours} hours"

        subject = f"Ticket SLA Deadline Approaching – {ticket.ticket_number}"
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #f59e0b;">SLA Deadline Approaching</h2>
                <p>A ticket's SLA deadline is approaching within {interval_hours} hour(s).</p>

                <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Ticket ID:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.ticket_number}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Subject:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.subject}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Assigned Agent:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{agent.name if agent else 'Unassigned'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Current Status:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.status.name if ticket.status else 'N/A'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Priority:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.priority.name if ticket.priority else 'N/A'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">SLA Deadline:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{deadline.strftime('%Y-%m-%d %H:%M UTC') if deadline else 'N/A'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Time Remaining:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{remaining}</td></tr>
                </table>

                <p style="margin: 20px 0;">
                    <a href="{manager_url}" style="background-color: #f59e0b; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; display: inline-block;">
                        View Ticket
                    </a>
                </p>

                <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                <p style="font-size: 12px; color: #888;">This is an automated notification from the Customer Support System.</p>
            </div>
        </body>
        </html>
        """
        return self.send_email(to_emails, subject, html)

    def send_sla_breached(self, to_emails: List[str], ticket, agent, manager_url: str) -> bool:
        """Send SLA deadline breached notification."""
        sla_record = getattr(ticket, 'sla_record', None)
        deadline = sla_record.resolution_deadline if sla_record else None
        breach_at = sla_record.breach_at if sla_record else None
        overdue = ""
        if deadline and breach_at:
            diff = breach_at - deadline
            hours = int(diff.total_seconds() / 3600)
            overdue = f"{hours} hour(s)"

        subject = f"URGENT: Ticket SLA Breached – {ticket.ticket_number}"
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #dc2626;">URGENT: SLA Breached</h2>
                <p style="color: #dc2626; font-weight: bold;">A ticket has passed its SLA resolution deadline without being resolved.</p>

                <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Ticket ID:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.ticket_number}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Customer:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.customer.name if hasattr(ticket, 'customer') and ticket.customer else 'N/A'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Subject:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.subject}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Assigned Agent:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{agent.name if agent else 'Unassigned'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Current Status:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.status.name if ticket.status else 'N/A'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Original SLA Deadline:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{deadline.strftime('%Y-%m-%d %H:%M UTC') if deadline else 'N/A'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Breach Time:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{breach_at.strftime('%Y-%m-%d %H:%M UTC') if breach_at else 'N/A'}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Overdue By:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{overdue}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #eee; font-weight: bold;">Priority:</td><td style="padding: 8px; border-bottom: 1px solid #eee;">{ticket.priority.name if ticket.priority else 'N/A'}</td></tr>
                </table>

                <p style="margin: 20px 0;">
                    <a href="{manager_url}" style="background-color: #dc2626; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; display: inline-block;">
                        View Ticket Immediately
                    </a>
                </p>

                <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                <p style="font-size: 12px; color: #888;">This is an automated notification from the Customer Support System.</p>
            </div>
        </body>
        </html>
        """
        return self.send_email(to_emails, subject, html)


email_service = EmailService()