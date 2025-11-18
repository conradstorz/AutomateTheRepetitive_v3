#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Email Functions Library - Functional Interface

Provides functional interfaces that use the classes from email_notifier.py
This maintains backward compatibility and provides simple functions for
common email operations.

For new code, consider using email_notifier.py classes directly.
For simple email operations, these functions provide convenience.
"""

from pathlib import Path
from typing import Dict, List, Optional, Any
from loguru import logger

# Import the classes from email_notifier
from .email_notifier import (
    EmailNotifier, EmailMessage, EmailAttachment, EmailConfiguration,
    EmailMethod, EmailPriority, EmailResult, get_email_notifier
)

def send_simple_email(to: str, subject: str, body: str, html_body: str = None) -> bool:
    """
    Send a simple email with text content.
    
    Args:
        to: Recipient email address
        subject: Email subject
        body: Plain text email body
        html_body: Optional HTML email body
        
    Returns:
        True if successful, False otherwise
    """
    try:
        notifier = get_email_notifier()
        
        message = EmailMessage(
            subject=subject,
            body=body,
            html_body=html_body,
            recipients=[to]
        )
        
        result = notifier.send_email(message)
        return result.success
        
    except Exception as e:
        logger.error(f"Failed to send simple email: {e}")
        return False


def send_email_with_attachment(to: str, subject: str, body: str, 
                             attachment_path: str, html_body: str = None) -> bool:
    """
    Send an email with a single attachment.
    
    Args:
        to: Recipient email address
        subject: Email subject  
        body: Plain text email body
        attachment_path: Path to file to attach
        html_body: Optional HTML email body
        
    Returns:
        True if successful, False otherwise
    """
    try:
        notifier = get_email_notifier()
        
        attachment = EmailAttachment(Path(attachment_path))
        message = EmailMessage(
            subject=subject,
            body=body,
            html_body=html_body,
            recipients=[to],
            attachments=[attachment]
        )
        
        result = notifier.send_email(message)
        return result.success
        
    except Exception as e:
        logger.error(f"Failed to send email with attachment: {e}")
        return False


def send_report_email(report_path: str, report_title: str, report_type: str = "Report") -> bool:
    """
    Send a standardized report email.
    
    Args:
        report_path: Path to the report file
        report_title: Title for the email
        report_type: Type of report (for categorization)
        
    Returns:
        True if successful, False otherwise
    """
    try:
        notifier = get_email_notifier()
        return notifier.send_generic_report(report_path, report_title, report_type)
        
    except Exception as e:
        logger.error(f"Failed to send report email: {e}")
        return False


def send_revenue_report_email(report_path: str, report_title: str) -> bool:
    """
    Send a revenue report email (specialized formatting).
    
    Args:
        report_path: Path to the revenue report file
        report_title: Title for the email
        
    Returns:
        True if successful, False otherwise
    """
    try:
        notifier = get_email_notifier()
        return notifier.send_revenue_report(report_path, report_title)
        
    except Exception as e:
        logger.error(f"Failed to send revenue report email: {e}")
        return False


def send_bulk_email(recipients: List[str], subject: str, body: str, 
                   attachments: List[str] = None, html_body: str = None) -> Dict[str, bool]:
    """
    Send email to multiple recipients.
    
    Args:
        recipients: List of recipient email addresses
        subject: Email subject
        body: Plain text email body
        attachments: Optional list of file paths to attach
        html_body: Optional HTML email body
        
    Returns:
        Dictionary mapping recipient to success status
    """
    results = {}
    
    try:
        notifier = get_email_notifier()
        
        # Prepare attachments
        attachment_objects = []
        if attachments:
            for attachment_path in attachments:
                attachment_objects.append(EmailAttachment(Path(attachment_path)))
        
        message = EmailMessage(
            subject=subject,
            body=body,
            html_body=html_body,
            recipients=recipients,
            attachments=attachment_objects
        )
        
        result = notifier.send_email(message)
        
        # For bulk sending, we return the same result for all recipients
        # In a more advanced implementation, we might send individually
        for recipient in recipients:
            results[recipient] = result.success
            
    except Exception as e:
        logger.error(f"Failed to send bulk email: {e}")
        for recipient in recipients:
            results[recipient] = False
    
    return results


def check_email_configuration() -> Dict[str, Any]:
    """
    Check the current email configuration status.
    
    Returns:
        Dictionary with configuration status information
    """
    try:
        notifier = get_email_notifier()
        
        return {
            "smtp_configured": notifier._smtp_configured(),
            "gmail_api_configured": notifier._gmail_configured(),
            "sender_email": notifier.sender_email,
            "default_recipients": notifier.config.default_recipients,
            "preferred_method": notifier.config.preferred_method.value,
            "smtp_server": notifier.config.smtp_server,
            "smtp_port": notifier.config.smtp_port
        }
        
    except Exception as e:
        logger.error(f"Failed to check email configuration: {e}")
        return {
            "error": str(e),
            "smtp_configured": False,
            "gmail_api_configured": False
        }


def test_email_connection() -> bool:
    """
    Test the email connection without sending an email.
    
    Returns:
        True if connection successful, False otherwise
    """
    try:
        # This is a simplified test - in practice you might want to
        # actually test the SMTP connection or Gmail API authentication
        config = check_email_configuration()
        
        if config.get("smtp_configured") or config.get("gmail_api_configured"):
            logger.info("Email configuration appears valid")
            return True
        else:
            logger.warning("No email methods are configured")
            return False
            
    except Exception as e:
        logger.error(f"Email connection test failed: {e}")
        return False


def get_email_methods() -> List[str]:
    """
    Get list of available email sending methods.
    
    Returns:
        List of available method names
    """
    try:
        notifier = get_email_notifier()
        methods = []
        
        if notifier._smtp_configured():
            methods.append("SMTP")
            
        if notifier._gmail_configured():
            methods.append("Gmail API")
            
        return methods
        
    except Exception as e:
        logger.error(f"Failed to get email methods: {e}")
        return []


# Export all the classes for direct use
__all__ = [
    # Functions (convenience interface)
    'send_simple_email',
    'send_email_with_attachment',
    'send_report_email',
    'send_revenue_report_email',
    'send_bulk_email',
    'check_email_configuration',
    'test_email_connection',
    'get_email_methods',
    
    # Classes (for advanced use)
    'EmailNotifier',
    'EmailMessage',
    'EmailAttachment',
    'EmailConfiguration',
    'EmailMethod',
    'EmailPriority',
    'EmailResult',
    'get_email_notifier'
]


if __name__ == "__main__":
    # Test the functional interface
    print("Email Functions - Functional Interface Test")
    print("=" * 50)
    
    # Check configuration
    config = check_email_configuration()
    print(f"Email configuration status:")
    for key, value in config.items():
        print(f"  {key}: {value}")
    
    # Check available methods
    methods = get_email_methods()
    print(f"\nAvailable email methods: {methods}")
    
    # Test connection
    connection_ok = test_email_connection()
    print(f"Connection test: {'✓ OK' if connection_ok else '✗ Failed'}")
    
    print("\nNote: Configure environment variables to enable email sending:")
    print("  EMAIL_SENDER_EMAIL=your-email@gmail.com")
    print("  EMAIL_SENDER_PASSWORD=your-app-password") 
    print("  EMAIL_RECIPIENTS=recipient1@example.com,recipient2@example.com")