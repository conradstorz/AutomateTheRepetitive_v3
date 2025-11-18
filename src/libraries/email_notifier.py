#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Email Service - Core Classes for Email Functionality

Comprehensive email library for AutomateTheRepetitive framework providing:
- SMTP email sending with authentication  
- Gmail API integration for both reading and sending
- Report email templates
- Attachment handling
- Unified configuration management
- Compatible with existing email examples

This consolidates functionality from unified_gmail_interface.py and provides
the EmailNotifier interface expected by enhanced_base_handler.py
"""

import os
import smtplib
import json
import base64
import mimetypes
import pickle
import re
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, date
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from loguru import logger
from dotenv import load_dotenv

# Try to import Gmail API libraries
try:
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from google.auth.exceptions import RefreshError
    from google.oauth2.credentials import Credentials
    GMAIL_API_AVAILABLE = True
    logger.info("Gmail API libraries available")
except ImportError:
    GMAIL_API_AVAILABLE = False
    logger.info("Gmail API not available - will use SMTP only")

# Try to import IMAP libraries
try:
    from imap_tools import MailBox, AND
    from imap_tools.errors import MailboxLoginError
    IMAP_AVAILABLE = True
except ImportError:
    IMAP_AVAILABLE = False
    logger.warning("imap_tools not available. IMAP functionality will be disabled.")

# Load environment variables
load_dotenv(override=True)


class EmailMethod(Enum):
    """Available email sending methods."""
    SMTP = "smtp"
    GMAIL_API = "gmail_api"
    AUTO = "auto"  # Choose best available method


class EmailPriority(Enum):
    """Email priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


@dataclass
class EmailAttachment:
    """Email attachment information."""
    file_path: Path
    filename: Optional[str] = None
    content_type: Optional[str] = None
    
    def __post_init__(self):
        """Auto-detect filename and content type if not provided."""
        if self.filename is None:
            self.filename = self.file_path.name
        
        if self.content_type is None:
            self.content_type, _ = mimetypes.guess_type(str(self.file_path))
            if self.content_type is None:
                self.content_type = 'application/octet-stream'


@dataclass
class EmailConfiguration:
    """Email configuration settings with unified Gmail interface compatibility."""
    # SMTP Settings
    smtp_server: Optional[str] = None
    smtp_port: int = 587
    sender_email: Optional[str] = None
    sender_password: Optional[str] = None
    sender_name: Optional[str] = None
    
    # Gmail API Settings (unified interface compatible)
    gmail_credentials_path: Optional[str] = None
    gmail_token_path: Optional[str] = None
    
    # IMAP Settings (from unified interface)
    gmail_username: Optional[str] = None
    gmail_password: Optional[str] = None
    
    # General Settings
    preferred_method: EmailMethod = EmailMethod.AUTO
    default_recipients: List[str] = field(default_factory=list)
    use_tls: bool = True
    timeout: int = 30
    download_dir: Optional[Path] = None
    ignore_file_types: List[str] = field(default_factory=lambda: ["gif", "bmp", "ico"])
    
    def load_from_environment(self):
        """Load configuration from environment variables (unified interface compatible)."""
        # SMTP configuration
        self.smtp_server = os.getenv('EMAIL_SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('EMAIL_SMTP_PORT', '587'))
        self.sender_email = os.getenv('EMAIL_SENDER_EMAIL')
        self.sender_password = os.getenv('EMAIL_SENDER_PASSWORD')
        self.sender_name = os.getenv('EMAIL_SENDER_NAME', self.sender_email)
        
        # Gmail API configuration (unified interface style)
        self.gmail_credentials_path = os.getenv('GMAIL_CREDENTIALS_PATH')
        self.gmail_token_path = os.getenv('GMAIL_TOKEN_PATH', 'gmail_token.json')
        
        # IMAP configuration (unified interface style)
        self.gmail_username = os.getenv('GMAIL_USERNAME')
        self.gmail_password = os.getenv('GMAIL_PASSWORD')
        
        # Recipients
        recipients_str = os.getenv('EMAIL_RECIPIENTS', '')
        if recipients_str:
            self.default_recipients = [email.strip() for email in recipients_str.split(',')]
        
        # Method preference
        method_str = os.getenv('EMAIL_METHOD', 'auto').lower()
        if method_str in [method.value for method in EmailMethod]:
            self.preferred_method = EmailMethod(method_str)
        
        # Download directory
        download_dir_str = os.getenv('EMAIL_DOWNLOAD_DIR')
        if download_dir_str:
            self.download_dir = Path(download_dir_str)
        else:
            self.download_dir = Path.cwd() / "email_attachments"
    
    def check_available_methods(self) -> Dict[str, bool]:
        """Check which authentication methods are available (from unified interface)."""
        methods = {}

        # Check Gmail API availability
        if GMAIL_API_AVAILABLE:
            if self.gmail_credentials_path and Path(self.gmail_credentials_path).exists():
                methods["gmail_api"] = True
            else:
                methods["gmail_api"] = False
        else:
            methods["gmail_api"] = False

        # Check IMAP availability
        if IMAP_AVAILABLE:
            if (self.gmail_username and self.gmail_password and 
                self.gmail_username != "your_email@gmail.com"):
                methods["imap"] = True
            else:
                methods["imap"] = False
        else:
            methods["imap"] = False
        
        # Check SMTP availability
        if self.sender_email and self.sender_password and self.smtp_server:
            methods["smtp"] = True
        else:
            methods["smtp"] = False

        return methods
    
    def select_preferred_method(self) -> str:
        """Select the preferred authentication method (from unified interface)."""
        available_methods = self.check_available_methods()
        
        if self.preferred_method == EmailMethod.SMTP and available_methods.get("smtp"):
            return "smtp"
        elif self.preferred_method == EmailMethod.GMAIL_API and available_methods.get("gmail_api"):
            return "gmail_api"
        elif self.preferred_method == EmailMethod.AUTO:
            # Prefer Gmail API > SMTP > IMAP for sending
            if available_methods.get("gmail_api"):
                return "gmail_api"
            elif available_methods.get("smtp"):
                return "smtp"
            elif available_methods.get("imap"):
                return "imap"
        
        return "none"
    
    def display_auth_status(self):
        """Display authentication status and available methods (from unified interface)."""
        print("\n=== Email Authentication Status ===")

        # Check .env file
        env_file = Path.cwd() / ".env"
        if env_file.exists():
            print(f"📄 .env file: Found at {env_file}")
        else:
            print("📄 .env file: Not found")

        print("\n--- Available Methods ---")

        available_methods = self.check_available_methods()

        # Gmail API status
        if GMAIL_API_AVAILABLE:
            if self.gmail_credentials_path:
                cred_file = Path(self.gmail_credentials_path)
                if cred_file.exists():
                    print(f"✅ Gmail API: Available (credentials: {cred_file})")
                else:
                    print(f"❌ Gmail API: Credentials file not found at {cred_file}")
            else:
                print("❌ Gmail API: GMAIL_CREDENTIALS_PATH not set")
        else:
            print("❌ Gmail API: Required libraries not installed")

        # SMTP status
        if available_methods.get("smtp"):
            print(f"✅ SMTP: Available (server: {self.smtp_server}:{self.smtp_port}, user: {self.sender_email})")
        else:
            print("❌ SMTP: Not properly configured")

        # IMAP status
        if IMAP_AVAILABLE:
            if (self.gmail_username and self.gmail_password and 
                self.gmail_username != "your_email@gmail.com"):
                print(f"✅ IMAP: Available (user: {self.gmail_username})")
            else:
                print("❌ IMAP: Credentials not properly configured")
        else:
            print("❌ IMAP: Required libraries not installed")

        preferred = self.select_preferred_method()
        print(f"\n🎯 Preferred Method: {preferred.upper()}")
        print("=" * 40)


@dataclass
class EmailMessage:
    """Complete email message data."""
    subject: str
    body: str
    recipients: List[str]
    html_body: Optional[str] = None
    attachments: List[EmailAttachment] = field(default_factory=list)
    priority: EmailPriority = EmailPriority.NORMAL
    sender_name: Optional[str] = None
    reply_to: Optional[str] = None


@dataclass 
class EmailResult:
    """Result of email sending operation."""
    success: bool
    message: str
    message_id: Optional[str] = None
    method_used: Optional[EmailMethod] = None
    error_details: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)


class SMTPEmailSender:
    """SMTP-based email sending."""
    
    def __init__(self, config: EmailConfiguration):
        self.config = config
    
    def send_email(self, email_message: EmailMessage) -> EmailResult:
        """Send email via SMTP."""
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = email_message.subject
            msg['From'] = f"{email_message.sender_name or self.config.sender_name or self.config.sender_email} <{self.config.sender_email}>"
            msg['To'] = ', '.join(email_message.recipients)
            
            if email_message.reply_to:
                msg['Reply-To'] = email_message.reply_to
            
            # Add priority header
            if email_message.priority != EmailPriority.NORMAL:
                priority_map = {
                    EmailPriority.LOW: "5",
                    EmailPriority.HIGH: "2", 
                    EmailPriority.URGENT: "1"
                }
                msg['X-Priority'] = priority_map.get(email_message.priority, "3")
            
            # Add text body
            text_part = MIMEText(email_message.body, 'plain', 'utf-8')
            msg.attach(text_part)
            
            # Add HTML body if provided
            if email_message.html_body:
                html_part = MIMEText(email_message.html_body, 'html', 'utf-8')
                msg.attach(html_part)
            
            # Add attachments
            for attachment in email_message.attachments:
                self._add_attachment(msg, attachment)
            
            # Send email
            with smtplib.SMTP(self.config.smtp_server, self.config.smtp_port) as server:
                if self.config.use_tls:
                    server.starttls()
                
                server.login(self.config.sender_email, self.config.sender_password)
                text = msg.as_string()
                server.sendmail(self.config.sender_email, email_message.recipients, text)
                
            logger.info(f"Email sent successfully via SMTP to {len(email_message.recipients)} recipients")
            return EmailResult(
                success=True,
                message="Email sent successfully via SMTP",
                method_used=EmailMethod.SMTP
            )
            
        except Exception as e:
            logger.error(f"SMTP email sending failed: {e}")
            return EmailResult(
                success=False,
                message="SMTP email sending failed",
                method_used=EmailMethod.SMTP,
                error_details=str(e)
            )
    
    def _add_attachment(self, msg: MIMEMultipart, attachment: EmailAttachment):
        """Add attachment to email message."""
        try:
            with open(attachment.file_path, "rb") as attachment_file:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment_file.read())
                
            encoders.encode_base64(part)
            part.add_header(
                'Content-Disposition',
                f'attachment; filename= "{attachment.filename}"'
            )
            msg.attach(part)
            
        except Exception as e:
            logger.error(f"Failed to attach file {attachment.file_path}: {e}")


class GmailAPISender:
    """Gmail API-based email sending with unified interface authentication."""
    
    def __init__(self, config: EmailConfiguration):
        self.config = config
        self.service = None
        
    def _authenticate(self) -> bool:
        """Authenticate with Gmail API using unified interface approach."""
        if not GMAIL_API_AVAILABLE:
            return False
            
        try:
            credentials_path = self.config.gmail_credentials_path
            if not credentials_path:
                logger.error("Gmail credentials path not configured")
                return False
                
            credentials_file = Path(credentials_path)
            if not credentials_file.exists():
                logger.error(f"Gmail credentials file not found: {credentials_file}")
                return False

            # Gmail API scopes for sending email
            scopes = ["https://www.googleapis.com/auth/gmail.send"]

            creds = None
            token_file = Path(self.config.gmail_token_path)

            # Load existing token if available (unified interface approach)
            if token_file.exists():
                with open(token_file, "rb") as token:
                    creds = pickle.load(token)

            # Refresh or create new credentials
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    try:
                        creds.refresh(Request())
                    except RefreshError:
                        token_file.unlink(missing_ok=True)
                        creds = None

                if not creds:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(credentials_file), scopes
                    )
                    creds = flow.run_local_server(port=0)

                # Save credentials (unified interface style)
                with open(token_file, "wb") as token:
                    pickle.dump(creds, token)

            self.service = build("gmail", "v1", credentials=creds)
            return True
            
        except Exception as e:
            logger.error(f"Gmail API authentication failed: {e}")
            return False
    
    def send_email(self, email_message: EmailMessage) -> EmailResult:
        """Send email via Gmail API."""
        if not self._authenticate():
            return EmailResult(
                success=False,
                message="Gmail API authentication failed",
                method_used=EmailMethod.GMAIL_API,
                error_details="Authentication failure"
            )
        
        try:
            # Create message
            msg = MIMEMultipart()
            msg['Subject'] = email_message.subject
            msg['From'] = f"{email_message.sender_name or self.config.sender_name or self.config.sender_email} <{self.config.sender_email}>"
            msg['To'] = ', '.join(email_message.recipients)
            
            # Add body
            msg.attach(MIMEText(email_message.body, 'plain'))
            if email_message.html_body:
                msg.attach(MIMEText(email_message.html_body, 'html'))
            
            # Add attachments
            for attachment in email_message.attachments:
                self._add_attachment(msg, attachment)
            
            # Send via API
            raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            message = {'raw': raw_message}
            
            result = self.service.users().messages().send(userId='me', body=message).execute()
            message_id = result.get('id')
            
            logger.info(f"Email sent successfully via Gmail API, message ID: {message_id}")
            return EmailResult(
                success=True,
                message="Email sent successfully via Gmail API",
                method_used=EmailMethod.GMAIL_API,
                message_id=message_id
            )
            
        except Exception as e:
            logger.error(f"Gmail API email sending failed: {e}")
            return EmailResult(
                success=False,
                message="Gmail API email sending failed", 
                method_used=EmailMethod.GMAIL_API,
                error_details=str(e)
            )
    
    def _add_attachment(self, msg: MIMEMultipart, attachment: EmailAttachment):
        """Add attachment to Gmail API message."""
        try:
            with open(attachment.file_path, "rb") as f:
                attachment_data = f.read()
                
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(attachment_data)
            encoders.encode_base64(part)
            part.add_header(
                'Content-Disposition',
                f'attachment; filename="{attachment.filename}"'
            )
            msg.attach(part)
            
        except Exception as e:
            logger.error(f"Failed to attach file {attachment.file_path}: {e}")


class EmailNotifier:
    """
    Main email notification service that handlers use.
    
    This class provides the interface expected by enhanced_base_handler.py
    and integrates unified Gmail interface capabilities.
    """
    
    def __init__(self, config: Optional[EmailConfiguration] = None):
        """Initialize email notifier with configuration."""
        self.config = config or EmailConfiguration()
        self.config.load_from_environment()
        
        # Initialize download directory
        if self.config.download_dir:
            self.config.download_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize senders based on available methods
        available_methods = self.config.check_available_methods()
        self.smtp_sender = SMTPEmailSender(self.config) if available_methods.get("smtp") else None
        self.gmail_sender = GmailAPISender(self.config) if available_methods.get("gmail_api") else None
        
        # Store available methods for reference
        self.available_methods = available_methods
        self.preferred_method = self.config.select_preferred_method()
        
        logger.info(f"EmailNotifier initialized. Available methods: {list(self.available_methods.keys())}")
        logger.info(f"Preferred method: {self.preferred_method}")
        
    def _smtp_configured(self) -> bool:
        """Check if SMTP is properly configured (for enhanced_base_handler compatibility)."""
        return bool(self.available_methods.get("smtp"))
    
    def _gmail_configured(self) -> bool:
        """Check if Gmail API is properly configured (for enhanced_base_handler compatibility)."""
        return bool(self.available_methods.get("gmail_api"))
    
    @property
    def sender_email(self) -> Optional[str]:
        """Getter for sender email (used by enhanced_base_handler)."""
        return self.config.sender_email or self.config.gmail_username
    
    @property  
    def sender_password(self) -> Optional[str]:
        """Getter for sender password (used by enhanced_base_handler)."""
        return self.config.sender_password or self.config.gmail_password
    
    @property
    def gmail_credentials_path(self) -> Optional[str]:
        """Getter for Gmail credentials path (used by enhanced_base_handler)."""
        return self.config.gmail_credentials_path
    
    def display_auth_status(self):
        """Display authentication status (unified interface compatibility)."""
        self.config.display_auth_status()
    
    def _choose_sender(self) -> Optional[Union[SMTPEmailSender, GmailAPISender]]:
        """Choose the best available email sender."""
        if self.preferred_method == "smtp" and self.smtp_sender:
            return self.smtp_sender
        elif self.preferred_method == "gmail_api" and self.gmail_sender:
            return self.gmail_sender
        elif self.preferred_method == "none":
            return None
        
        # Fallback for auto mode
        return self.gmail_sender or self.smtp_sender
    
    def send_email(self, email_message: EmailMessage) -> EmailResult:
        """Send an email using the best available method."""
        sender = self._choose_sender()
        
        if not sender:
            return EmailResult(
                success=False,
                message="No email sending method configured",
                error_details="Neither SMTP nor Gmail API is properly configured"
            )
        
        # Use default recipients if none specified
        if not email_message.recipients and self.config.default_recipients:
            email_message.recipients = self.config.default_recipients.copy()
        
        if not email_message.recipients:
            return EmailResult(
                success=False,
                message="No recipients specified",
                error_details="Email recipients not configured"
            )
        
        return sender.send_email(email_message)
    
    def send_revenue_report(self, report_path: str, report_title: str) -> bool:
        """
        Send revenue report (method expected by enhanced_base_handler).
        
        Args:
            report_path: Path to the report file
            report_title: Title for the email
            
        Returns:
            True if successful, False otherwise
        """
        try:
            report_file = Path(report_path)
            
            # Create email message
            subject = f"📊 {report_title}"
            body = f"""
Revenue Report Generated

Report: {report_title}
Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}
File: {report_file.name}

This automated report contains the latest revenue analysis.

Best regards,
Automated Reporting System
"""
            
            html_body = f"""
<html>
<body>
<h2>📊 Revenue Report Generated</h2>
<p><strong>Report:</strong> {report_title}</p>
<p><strong>Generated:</strong> {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
<p><strong>File:</strong> {report_file.name}</p>
<br>
<p>This automated report contains the latest revenue analysis.</p>
<br>
<p>Best regards,<br>
<em>Automated Reporting System</em></p>
</body>
</html>
"""
            
            email_message = EmailMessage(
                subject=subject,
                body=body,
                html_body=html_body,
                recipients=[],  # Will use default recipients
                attachments=[EmailAttachment(report_file)] if report_file.exists() else []
            )
            
            result = self.send_email(email_message)
            return result.success
            
        except Exception as e:
            logger.error(f"Failed to send revenue report: {e}")
            return False
    
    def send_generic_report(self, report_path: str, report_title: str, report_type: str = "Report") -> bool:
        """
        Send generic report (method expected by enhanced_base_handler).
        
        Args:
            report_path: Path to the report file  
            report_title: Title for the email
            report_type: Type of report (e.g., handler name)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            report_file = Path(report_path)
            
            # Create email message
            subject = f"📋 {report_title}"
            body = f"""
{report_type} Report Generated

Report: {report_title}
Type: {report_type}
Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}
File: {report_file.name}

This automated report has been generated and is attached.

Best regards,
Automated Reporting System
"""
            
            html_body = f"""
<html>
<body>
<h2>📋 {report_type} Report Generated</h2>
<p><strong>Report:</strong> {report_title}</p>
<p><strong>Type:</strong> {report_type}</p>
<p><strong>Generated:</strong> {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
<p><strong>File:</strong> {report_file.name}</p>
<br>
<p>This automated report has been generated and is attached.</p>
<br>
<p>Best regards,<br>
<em>Automated Reporting System</em></p>
</body>
</html>
"""
            
            email_message = EmailMessage(
                subject=subject,
                body=body,
                html_body=html_body,
                recipients=[],  # Will use default recipients
                attachments=[EmailAttachment(report_file)] if report_file.exists() else []
            )
            
            result = self.send_email(email_message)
            return result.success
            
        except Exception as e:
            logger.error(f"Failed to send generic report: {e}")
            return False


# Global email notifier instance
_email_notifier = None

def get_email_notifier() -> EmailNotifier:
    """Get the global email notifier instance."""
    global _email_notifier
    if _email_notifier is None:
        _email_notifier = EmailNotifier()
    return _email_notifier


if __name__ == "__main__":
    # Example usage and testing
    print("Email Service - Core Classes Example")
    print("=" * 40)
    
    # Create email notifier
    notifier = EmailNotifier()
    
    print(f"SMTP configured: {notifier._smtp_configured()}")
    print(f"Gmail API configured: {notifier._gmail_configured()}")
    print(f"Sender email: {notifier.sender_email}")
    print(f"Default recipients: {notifier.config.default_recipients}")
    
    # Test with a simple message (won't actually send without proper config)
    test_message = EmailMessage(
        subject="Test Message",
        body="This is a test email from the email service.",
        recipients=["test@example.com"]
    )
    
    print(f"\nTest message created: {test_message.subject}")
    print("Note: Configure environment variables to actually send emails")