#!/usr/bin/env python3
"""
Email Classification Script
Processes the email summary JSON file to classify emails by sender
and sub-group them by various distinguishing characteristics.
"""

import json
import re
from datetime import datetime
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Any

from loguru import logger


class EmailClassifier:
    """Classifies emails by sender and various characteristics"""
    
    def __init__(self, summary_file_path: str):
        """Initialize with path to email summary JSON file"""
        self.summary_file_path = Path(summary_file_path)
        self.emails = []
        self.classifications = defaultdict(lambda: defaultdict(list))
        
    def load_email_data(self):
        """Load email data from JSON summary file"""
        logger.info(f"Loading email data from {self.summary_file_path}")
        
        try:
            with open(self.summary_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.emails = data.get('emails', [])
                logger.info(f"Loaded {len(self.emails)} emails")
        except Exception as e:
            logger.error(f"Failed to load email data: {e}")
            raise
    
    def extract_sender_domain(self, sender: str) -> str:
        """Extract domain from sender email address"""
        if not sender:
            return "unknown"
        
        # Extract email from sender string like "Name <email@domain.com>"
        email_match = re.search(r'<([^>]+)>', sender)
        if email_match:
            email = email_match.group(1)
        else:
            email = sender
        
        # Extract domain
        if '@' in email:
            return email.split('@')[-1].lower()
        return "unknown"
    
    def clean_sender_name(self, sender: str) -> str:
        """Clean and standardize sender name"""
        if not sender:
            return "Unknown Sender"
        
        # Extract name part or email
        email_match = re.search(r'^([^<]+)<([^>]+)>$', sender.strip())
        if email_match:
            name = email_match.group(1).strip()
            email = email_match.group(2).strip()
            return name if name else email
        
        return sender.strip()
    
    def detect_email_type(self, email: Dict[str, Any]) -> List[str]:
        """Detect the type/category of email based on content and attachments"""
        types = []
        
        subject = email.get('subject', '').lower()
        text_body = email.get('text_body', '').lower()
        html_body = email.get('html_body', '').lower()
        attachments = email.get('attachment_details', [])
        has_attachments = email.get('has_attachments', False)
        
        # Check for invoices
        invoice_keywords = ['invoice', 'bill', 'payment', 'due', 'receipt', 'statement']
        if any(keyword in subject for keyword in invoice_keywords):
            types.append('invoice')
        
        # Check for newsletters/marketing
        newsletter_keywords = ['newsletter', 'unsubscribe', 'marketing', 'promotion', 'deal', 'sale']
        if any(keyword in subject or keyword in text_body for keyword in newsletter_keywords):
            types.append('newsletter')
        
        # Check for notifications
        notification_keywords = ['notification', 'alert', 'reminder', 'update', 'confirmation']
        if any(keyword in subject for keyword in notification_keywords):
            types.append('notification')
        
        # Check for reports
        report_keywords = ['report', 'summary', 'status', 'analytics', 'dashboard']
        if any(keyword in subject for keyword in report_keywords):
            types.append('report')
        
        # Check for security/authentication
        security_keywords = ['security', 'login', 'password', 'verification', 'authenticate', '2fa', 'otp']
        if any(keyword in subject or keyword in text_body for keyword in security_keywords):
            types.append('security')
        
        # Attachment-based classification
        if has_attachments:
            types.append('has_attachments')
            
            # Check attachment types
            pdf_attachments = [att for att in attachments if att.get('filename', '').lower().endswith('.pdf')]
            image_attachments = [att for att in attachments if any(att.get('filename', '').lower().endswith(ext) 
                                for ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp'])]
            csv_attachments = [att for att in attachments if att.get('filename', '').lower().endswith('.csv')]
            
            if pdf_attachments:
                types.append('pdf_attachments')
            if image_attachments:
                types.append('image_attachments')
            if csv_attachments:
                types.append('csv_attachments')
        else:
            types.append('no_attachments')
        
        # Check for automated emails
        auto_keywords = ['noreply', 'no-reply', 'donotreply', 'automated', 'auto-generated']
        sender = email.get('from', '').lower()
        if any(keyword in sender for keyword in auto_keywords):
            types.append('automated')
        
        # Default type if none detected
        if not types:
            types.append('general')
            
        return types
    
    def classify_emails(self):
        """Classify all emails by sender and characteristics"""
        logger.info("Starting email classification...")
        
        for email in self.emails:
            sender = email.get('from', 'Unknown Sender')
            clean_sender = self.clean_sender_name(sender)
            email_types = self.detect_email_type(email)
            
            # Add metadata to email
            email['sender_clean'] = clean_sender
            email['sender_domain'] = self.extract_sender_domain(sender)
            email['detected_types'] = email_types
            
            # Group by sender, then by types
            for email_type in email_types:
                self.classifications[clean_sender][email_type].append(email)
        
        logger.info(f"Classified emails from {len(self.classifications)} unique senders")
    
    def generate_classification_summary(self) -> Dict[str, Any]:
        """Generate a summary of the classification results"""
        summary = {
            'generation_timestamp': datetime.now().isoformat(),
            'total_senders': len(self.classifications),
            'total_emails': len(self.emails),
            'sender_summary': {},
            'type_summary': defaultdict(int),
            'detailed_classifications': {}
        }
        
        # Generate sender summary
        for sender, types_dict in self.classifications.items():
            sender_info = {
                'total_emails': sum(len(emails) for emails in types_dict.values()),
                'email_types': {},
                'domains': set()
            }
            
            for email_type, emails in types_dict.items():
                sender_info['email_types'][email_type] = len(emails)
                summary['type_summary'][email_type] += len(emails)
                
                # Collect domains
                for email in emails:
                    sender_info['domains'].add(email['sender_domain'])
            
            sender_info['domains'] = list(sender_info['domains'])
            summary['sender_summary'][sender] = sender_info
        
        # Generate detailed classifications
        for sender, types_dict in self.classifications.items():
            detailed_sender = {
                'total_emails': sum(len(emails) for emails in types_dict.values()),
                'types': {}
            }
            
            for email_type, emails in types_dict.items():
                type_info = {
                    'count': len(emails),
                    'emails': []
                }
                
                for email in emails:
                    email_summary = {
                        'uid': email.get('uid'),
                        'subject': email.get('subject'),
                        'date': email.get('date'),
                        'has_attachments': email.get('has_attachments', False),
                        'attachment_count': email.get('attachment_count', 0),
                        'detected_types': email.get('detected_types', [])
                    }
                    type_info['emails'].append(email_summary)
                
                # Sort emails by date (newest first)
                type_info['emails'].sort(key=lambda x: x.get('date', ''), reverse=True)
                detailed_sender['types'][email_type] = type_info
            
            summary['detailed_classifications'][sender] = detailed_sender
        
        return summary
    
    def save_classification_results(self, output_path: str = None):
        """Save classification results to JSON file"""
        if output_path is None:
            today = datetime.now().strftime("%Y%m%d")
            output_path = Path("email_attachments") / f"{today}_email_classification.json"
        else:
            output_path = Path(output_path)
        
        summary = self.generate_classification_summary()
        
        logger.info(f"Saving classification results to {output_path}")
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        
        return output_path, summary
    
    def print_summary_report(self):
        """Print a summary report to console"""
        summary = self.generate_classification_summary()
        
        print("\n" + "="*80)
        print("EMAIL CLASSIFICATION SUMMARY")
        print("="*80)
        print(f"Total Emails: {summary['total_emails']}")
        print(f"Total Senders: {summary['total_senders']}")
        print(f"Generated: {summary['generation_timestamp']}")
        
        print("\n" + "-"*50)
        print("TOP EMAIL TYPES:")
        print("-"*50)
        sorted_types = sorted(summary['type_summary'].items(), key=lambda x: x[1], reverse=True)
        for email_type, count in sorted_types[:10]:
            print(f"{email_type:25} {count:5} emails")
        
        print("\n" + "-"*50)
        print("TOP SENDERS BY EMAIL COUNT:")
        print("-"*50)
        sorted_senders = sorted(summary['sender_summary'].items(), 
                               key=lambda x: x[1]['total_emails'], reverse=True)
        for sender, info in sorted_senders[:10]:
            print(f"{sender[:40]:40} {info['total_emails']:5} emails")
        
        print("\n" + "-"*50)
        print("SENDER BREAKDOWN (Top 5):")
        print("-"*50)
        for sender, info in sorted_senders[:5]:
            print(f"\n{sender} ({info['total_emails']} emails):")
            sorted_types = sorted(info['email_types'].items(), key=lambda x: x[1], reverse=True)
            for email_type, count in sorted_types:
                print(f"  • {email_type:20} {count:3} emails")


def main():
    """Main function to run email classification"""
    logger.info("Starting email classification process")
    
    # Find the most recent email summary file
    today = datetime.now().strftime("%Y%m%d")
    summary_file = Path("email_attachments") / f"{today}_email_summary.json"
    
    if not summary_file.exists():
        logger.error(f"Email summary file not found: {summary_file}")
        print(f"Error: Could not find email summary file: {summary_file}")
        print("Please run the email summarizer first with: uv run email_summarizer_500.py")
        return
    
    try:
        # Initialize classifier
        classifier = EmailClassifier(summary_file)
        
        # Load and classify emails
        classifier.load_email_data()
        classifier.classify_emails()
        
        # Save results and print summary
        output_path, summary = classifier.save_classification_results()
        classifier.print_summary_report()
        
        print("\n✅ Classification complete!")
        print(f"📄 Results saved to: {output_path.absolute()}")
        
    except Exception as e:
        logger.error(f"Classification failed: {e}")
        print(f"❌ Classification failed: {e}")
        raise


if __name__ == "__main__":
    main()