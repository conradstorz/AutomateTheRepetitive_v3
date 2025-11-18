#!/usr/bin/env python3
"""
Email Summarizer Script

Fetches the 500 most recent emails using the unified Gmail interface and creates
a comprehensive JSON summary with all metadata and attachment information.

Output: {YYYYMMDD}_email_summary.json

Features:
- Uses UnifiedGmailInterface for authentication flexibility
- Extracts complete email metadata
- Includes attachment information and file existence
- Handles both Gmail API and IMAP methods automatically
- Comprehensive error handling and logging
- JSON serialization for datetime objects
"""

import json
from pathlib import Path
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from dataclasses import asdict
from loguru import logger

from libraries.unified_gmail_interface import UnifiedGmailInterface, EmailMessage


class EmailSummaryEncoder(json.JSONEncoder):
    """Custom JSON encoder to handle datetime and other non-serializable objects."""
    
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif isinstance(obj, date):
            return obj.isoformat()
        elif isinstance(obj, Path):
            return str(obj)
        return super().default(obj)


class EmailSummarizer:
    """
    Email summarizer that fetches recent emails and creates comprehensive summaries.
    """
    
    def __init__(self, download_dir: Optional[str] = None):
        """
        Initialize the email summarizer.
        
        Args:
            download_dir: Directory for attachment downloads (optional)
        """
        self.gmail_interface = UnifiedGmailInterface(download_dir=download_dir)
        self.summary_data = {
            "summary_metadata": {
                "generated_at": datetime.now(),
                "script_version": "1.0.0",
                "gmail_method": self.gmail_interface.preferred_method,
                "available_methods": self.gmail_interface.available_methods
            },
            "account_stats": {},
            "emails": [],
            "attachment_summary": {
                "total_attachments": 0,
                "total_size_bytes": 0,
                "file_types": {},
                "largest_files": []
            },
            "sender_analysis": {},
            "date_analysis": {}
        }
    
    def fetch_and_summarize(self, email_count: int = 500, include_attachments: bool = True) -> Dict[str, Any]:
        """
        Fetch recent emails and create comprehensive summary.
        
        Args:
            email_count: Number of recent emails to fetch
            include_attachments: Whether to process attachments
            
        Returns:
            Complete summary dictionary
        """
        logger.info(f"Starting email summary for {email_count} most recent emails")
        
        try:
            # Display authentication status
            logger.info("Checking Gmail authentication...")
            self.gmail_interface.display_auth_status()
            
            # Get account statistics
            logger.info("Fetching account statistics...")
            try:
                account_stats = self.gmail_interface.get_account_statistics()
                self.summary_data["account_stats"] = asdict(account_stats)
            except NotImplementedError:
                logger.warning("Account statistics not available with current method")
                self.summary_data["account_stats"] = {"note": "Statistics not available with current authentication method"}
            
            # Fetch emails
            logger.info(f"Fetching {email_count} most recent emails...")
            emails = self.gmail_interface.fetch_emails(
                limit=email_count,
                include_attachments=include_attachments,
                mark_as_seen=False  # Don't mark as read
            )
            
            logger.info(f"Successfully fetched {len(emails)} emails")
            
            # Process emails
            self._process_emails(emails)
            
            # Generate analytics
            self._generate_analytics()
            
            logger.info("Email summary completed successfully")
            return self.summary_data
            
        except Exception as e:
            logger.error(f"Error during email summarization: {e}")
            self.summary_data["error"] = {
                "message": str(e),
                "type": type(e).__name__,
                "occurred_at": datetime.now()
            }
            return self.summary_data
    
    def _process_emails(self, emails: List[EmailMessage]) -> None:
        """Process emails and extract comprehensive metadata."""
        logger.info("Processing email metadata and attachments...")
        
        for i, email in enumerate(emails):
            logger.debug(f"Processing email {i+1}/{len(emails)}: {email.subject[:50]}...")
            
            # Convert email to dictionary with enhanced metadata
            email_data = {
                "uid": email.uid,
                "subject": email.subject,
                "from": email.from_,
                "to": email.to,
                "cc": email.cc or [],
                "bcc": email.bcc or [],
                "date": email.date,
                "flags": email.flags or [],
                "headers": email.headers,
                "text_length": len(email.text) if email.text else 0,
                "html_length": len(email.html) if email.html else 0,
                "has_text": bool(email.text and email.text.strip()),
                "has_html": bool(email.html and email.html.strip()),
                "attachment_count": len(email.attachments),
                "attachments": []
            }
            
            # Process attachments with detailed information
            total_attachment_size = 0
            for attachment in email.attachments:
                attachment_info = {
                    "filename": attachment.get("filename", "unknown"),
                    "safe_filename": attachment.get("safe_filename", "unknown"),
                    "content_type": attachment.get("content_type", "unknown"),
                    "size_bytes": attachment.get("size", 0),
                    "size_human": self._format_file_size(attachment.get("size", 0)),
                    "file_extension": Path(attachment.get("filename", "")).suffix.lower(),
                    "path": attachment.get("path", ""),
                    "file_exists": Path(attachment.get("path", "")).exists() if attachment.get("path") else False
                }
                
                email_data["attachments"].append(attachment_info)
                total_attachment_size += attachment.get("size", 0)
                
                # Update attachment summary statistics
                self.summary_data["attachment_summary"]["total_attachments"] += 1
                self.summary_data["attachment_summary"]["total_size_bytes"] += attachment.get("size", 0)
                
                # Track file types
                file_ext = attachment_info["file_extension"]
                if file_ext:
                    if file_ext not in self.summary_data["attachment_summary"]["file_types"]:
                        self.summary_data["attachment_summary"]["file_types"][file_ext] = 0
                    self.summary_data["attachment_summary"]["file_types"][file_ext] += 1
            
            email_data["total_attachment_size"] = total_attachment_size
            email_data["total_attachment_size_human"] = self._format_file_size(total_attachment_size)
            
            # Add sender domain analysis
            sender_email = email.from_
            if "@" in sender_email:
                sender_domain = sender_email.split("@")[-1].lower()
                email_data["sender_domain"] = sender_domain
            else:
                email_data["sender_domain"] = "unknown"
            
            self.summary_data["emails"].append(email_data)
    
    def _generate_analytics(self) -> None:
        """Generate additional analytics from processed emails."""
        logger.info("Generating email analytics...")
        
        # Sender analysis
        sender_counts = {}
        domain_counts = {}
        
        # Date analysis
        date_counts = {}
        
        for email in self.summary_data["emails"]:
            # Sender analysis
            sender = email["from"]
            if sender not in sender_counts:
                sender_counts[sender] = 0
            sender_counts[sender] += 1
            
            # Domain analysis
            domain = email.get("sender_domain", "unknown")
            if domain not in domain_counts:
                domain_counts[domain] = 0
            domain_counts[domain] += 1
            
            # Date analysis (by date only, not time)
            email_date = email["date"]
            if isinstance(email_date, str):
                try:
                    email_date = datetime.fromisoformat(email_date.replace('Z', '+00:00'))
                except:
                    continue
            
            date_key = email_date.date().isoformat()
            if date_key not in date_counts:
                date_counts[date_key] = 0
            date_counts[date_key] += 1
        
        # Store top senders and domains
        self.summary_data["sender_analysis"] = {
            "top_senders": dict(sorted(sender_counts.items(), key=lambda x: x[1], reverse=True)[:20]),
            "top_domains": dict(sorted(domain_counts.items(), key=lambda x: x[1], reverse=True)[:20]),
            "total_unique_senders": len(sender_counts),
            "total_unique_domains": len(domain_counts)
        }
        
        # Store date analysis
        self.summary_data["date_analysis"] = {
            "emails_by_date": dict(sorted(date_counts.items(), reverse=True)[:30]),
            "date_range": {
                "earliest": min(date_counts.keys()) if date_counts else None,
                "latest": max(date_counts.keys()) if date_counts else None,
                "span_days": len(date_counts)
            }
        }
        
        # Update attachment summary with largest files
        all_attachments = []
        for email in self.summary_data["emails"]:
            for attachment in email["attachments"]:
                all_attachments.append({
                    "filename": attachment["filename"],
                    "size_bytes": attachment["size_bytes"],
                    "size_human": attachment["size_human"],
                    "email_subject": email["subject"][:50] + "..." if len(email["subject"]) > 50 else email["subject"],
                    "email_from": email["from"]
                })
        
        # Sort by size and take top 10
        all_attachments.sort(key=lambda x: x["size_bytes"], reverse=True)
        self.summary_data["attachment_summary"]["largest_files"] = all_attachments[:10]
        
        # Format total attachment size
        self.summary_data["attachment_summary"]["total_size_human"] = self._format_file_size(
            self.summary_data["attachment_summary"]["total_size_bytes"]
        )
    
    def _format_file_size(self, size_bytes: int) -> str:
        """Format file size in human-readable format."""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        size = float(size_bytes)
        
        while size >= 1024.0 and i < len(size_names) - 1:
            size /= 1024.0
            i += 1
        
        return f"{size:.1f} {size_names[i]}"
    
    def save_summary(self, output_dir: Optional[str] = None) -> Path:
        """
        Save the email summary to a JSON file with today's date.
        
        Args:
            output_dir: Directory to save the file (defaults to current directory)
            
        Returns:
            Path to the saved file
        """
        if output_dir:
            output_path = Path(output_dir)
        else:
            output_path = Path.cwd()
        
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Generate filename with today's date
        today = datetime.now().strftime("%Y%m%d")
        filename = f"{today}_email_summary.json"
        file_path = output_path / filename
        
        logger.info(f"Saving email summary to: {file_path}")
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.summary_data, f, cls=EmailSummaryEncoder, indent=2, ensure_ascii=False)
            
            logger.info(f"Email summary saved successfully: {file_path}")
            return file_path
            
        except Exception as e:
            logger.error(f"Error saving email summary: {e}")
            raise


def main():
    """Main function to run the email summarizer."""
    # Configure logging
    logger.add(
        "email_summarizer.log",
        rotation="1 day",
        retention="30 days",
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
    )
    
    try:
        # Initialize summarizer
        summarizer = EmailSummarizer()
        
        # Fetch and summarize emails
        summary = summarizer.fetch_and_summarize(email_count=500, include_attachments=True)
        
        # Save to JSON file
        output_file = summarizer.save_summary()
        
        # Print summary statistics
        print("\n" + "="*60)
        print("📧 EMAIL SUMMARY COMPLETED")
        print("="*60)
        print(f"📄 Output file: {output_file}")
        print(f"📊 Total emails processed: {len(summary.get('emails', []))}")
        print(f"📎 Total attachments: {summary.get('attachment_summary', {}).get('total_attachments', 0)}")
        print(f"💾 Total attachment size: {summary.get('attachment_summary', {}).get('total_size_human', '0 B')}")
        print(f"👥 Unique senders: {summary.get('sender_analysis', {}).get('total_unique_senders', 0)}")
        print(f"🌐 Unique domains: {summary.get('sender_analysis', {}).get('total_unique_domains', 0)}")
        print(f"🔧 Gmail method used: {summary.get('summary_metadata', {}).get('gmail_method', 'unknown')}")
        
        if summary.get('error'):
            print(f"⚠️  Warning: {summary['error']['message']}")
        
        print("="*60)
        
    except Exception as e:
        logger.error(f"Fatal error in main: {e}")
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()