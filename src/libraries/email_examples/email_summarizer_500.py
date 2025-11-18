#!/usr/bin/env python3
"""
Email Summarizer Script
Fetches the 500 most recent emails using unified_gmail_interface.py
and creates a JSON summary with all metadata and attachment information.
"""

import json
from datetime import datetime
from pathlib import Path

from libraries.unified_gmail_interface import UnifiedGmailInterface
from loguru import logger


def extract_email_metadata(email_message):
    """
    Extract comprehensive metadata from EmailMessage object
    
    Args:
        email_message: EmailMessage object from unified_gmail_interface
        
    Returns:
        dict: Formatted email metadata
    """
    metadata = {
        "uid": email_message.uid,
        "subject": email_message.subject,
        "from": email_message.from_,
        "to": email_message.to,
        "cc": email_message.cc,
        "bcc": email_message.bcc,
        "date": email_message.date.isoformat() if email_message.date else None,
        "text_body": email_message.text,
        "html_body": email_message.html,
        "has_attachments": len(email_message.attachments) > 0,
        "attachment_count": len(email_message.attachments),
        "attachment_details": email_message.attachments,
        "headers": email_message.headers,
        "flags": email_message.flags or []
    }
    
    return metadata


def main():
    """Main function to fetch and summarize emails"""
    logger.info("Starting email summarization for 500 most recent emails")
    
    try:
        # Initialize the Gmail interface
        gmail_interface = UnifiedGmailInterface()
        
        # Fetch the 500 most recent emails
        logger.info("Fetching 500 most recent emails...")
        emails = gmail_interface.fetch_emails(limit=500, include_attachments=True)
        
        if not emails:
            logger.warning("No emails fetched")
            return
        
        logger.info(f"Successfully fetched {len(emails)} emails")
        
        # Process each email to extract metadata
        email_summaries = []
        
        for i, email in enumerate(emails, 1):
            logger.info(f"Processing email {i}/{len(emails)}")
            
            try:
                metadata = extract_email_metadata(email)
                email_summaries.append(metadata)
            except Exception as e:
                logger.error(f"Failed to process email {i}: {e}")
                continue
        
        # Create summary data structure
        summary_data = {
            "generation_timestamp": datetime.now().isoformat(),
            "total_emails_processed": len(email_summaries),
            "total_emails_with_attachments": sum(1 for email in email_summaries if email["has_attachments"]),
            "total_attachments": sum(email["attachment_count"] for email in email_summaries),
            "emails": email_summaries
        }
        
        # Generate output filename with today's date in email_attachments directory
        today = datetime.now().strftime("%Y%m%d")
        output_filename = f"{today}_email_summary.json"
        output_path = Path("email_attachments") / output_filename
        
        # Write to JSON file
        logger.info(f"Writing summary to {output_path}")
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(summary_data, f, indent=2, ensure_ascii=False)
        
        logger.success("Email summary completed successfully!")
        logger.info(f"Output file: {output_path.absolute()}")
        logger.info(f"Total emails processed: {summary_data['total_emails_processed']}")
        logger.info(f"Emails with attachments: {summary_data['total_emails_with_attachments']}")
        logger.info(f"Total attachments: {summary_data['total_attachments']}")
        
    except Exception as e:
        logger.error(f"Error during email summarization: {e}")
        raise


if __name__ == "__main__":
    main()