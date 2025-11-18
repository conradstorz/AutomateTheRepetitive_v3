#!/usr/bin/env python3
"""
Invoice Attachment Downloader
Downloads invoice-style attachments with simplified, traceable filenames.
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
import base64

from libraries.unified_gmail_interface import UnifiedGmailInterface
from loguru import logger


class InvoiceAttachmentDownloader:
    """Downloads and organizes invoice attachments"""
    
    def __init__(self, download_dir: str = None):
        """Initialize with download directory"""
        if download_dir is None:
            # Use system Downloads directory
            download_dir = Path.home() / "Downloads" / "Email_Invoices"
        
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        
        self.gmail_interface = UnifiedGmailInterface()
        self.downloaded_files = []
        
    def is_invoice_attachment(self, attachment: Dict[str, Any], email: Dict[str, Any]) -> bool:
        """Determine if an attachment is likely an invoice"""
        filename = attachment.get('filename', '').lower()
        email_subject = email.get('subject', '').lower()
        email_body = email.get('text_body', '').lower()
        sender = email.get('from', '').lower()
        
        # Invoice indicators in filename
        invoice_filename_keywords = [
            'invoice', 'bill', 'receipt', 'statement', 'payment', 
            'due', 'summary', 'account', 'charges', 'billing'
        ]
        
        # Invoice indicators in subject/body
        invoice_content_keywords = [
            'invoice', 'bill', 'payment', 'due', 'receipt', 'statement',
            'amount due', 'total', 'charges', 'billing', 'payment reminder'
        ]
        
        # Check filename
        filename_match = any(keyword in filename for keyword in invoice_filename_keywords)
        
        # Check email content
        content_match = any(keyword in email_subject or keyword in email_body 
                          for keyword in invoice_content_keywords)
        
        # PDF files are more likely to be invoices
        is_pdf = filename.endswith('.pdf')
        
        # Known invoice senders
        invoice_senders = [
            'noreply', 'billing', 'invoice', 'accounts', 'payment',
            'statement', 'receipt', 'finance', 'accounting'
        ]
        sender_match = any(keyword in sender for keyword in invoice_senders)
        
        # Score the likelihood
        score = 0
        if filename_match: score += 3
        if content_match: score += 2
        if is_pdf: score += 2
        if sender_match: score += 1
        
        # Consider it an invoice if score >= 3
        return score >= 3
    
    def sanitize_filename(self, text: str) -> str:
        """Sanitize text for use in filename"""
        # Remove/replace invalid filename characters
        text = re.sub(r'[<>:"/\\|?*]', '_', text)
        # Remove extra whitespace and special characters
        text = re.sub(r'[^\w\s\-_.]', '', text)
        # Replace multiple spaces/underscores with single underscore
        text = re.sub(r'[\s_]+', '_', text)
        # Trim and remove leading/trailing underscores
        text = text.strip('_')
        # Limit length
        return text[:50] if len(text) > 50 else text
    
    def extract_sender_identifier(self, sender: str) -> str:
        """Extract a clean identifier from sender"""
        # Extract email or name
        email_match = re.search(r'<([^>]+)>', sender)
        if email_match:
            email = email_match.group(1)
            # Get domain without TLD for brevity
            if '@' in email:
                domain = email.split('@')[1]
                # Remove common TLDs
                domain = re.sub(r'\.(com|org|net|gov|edu)$', '', domain)
                return self.sanitize_filename(domain)
        
        # Fallback to sender name
        name = re.sub(r'<[^>]+>', '', sender).strip()
        return self.sanitize_filename(name)
    
    def generate_filename(self, email: Dict[str, Any], attachment: Dict[str, Any]) -> str:
        """Generate a human-readable and machine-traceable filename"""
        
        # Extract components
        email_date = email.get('date', '')
        sender = email.get('from', 'Unknown')
        subject = email.get('subject', 'No_Subject')
        original_filename = attachment.get('filename', 'attachment')
        email_uid = email.get('uid', 'unknown')
        
        # Parse date
        try:
            if email_date:
                dt = datetime.fromisoformat(email_date.replace('Z', '+00:00'))
                date_str = dt.strftime('%Y%m%d')
            else:
                date_str = datetime.now().strftime('%Y%m%d')
        except:
            date_str = datetime.now().strftime('%Y%m%d')
        
        # Clean components
        sender_id = self.extract_sender_identifier(sender)
        subject_clean = self.sanitize_filename(subject)
        
        # Get file extension
        file_ext = Path(original_filename).suffix.lower()
        if not file_ext:
            file_ext = '.pdf'  # Default for likely invoices
        
        # Generate filename parts
        parts = [
            date_str,                    # Date: 20250921
            sender_id,                   # Sender: amazon
            subject_clean,               # Subject: order_confirmation
            f"UID{email_uid}"           # Unique identifier: UID1234567
        ]
        
        # Combine parts with underscores
        filename_base = '_'.join(part for part in parts if part)
        
        # Ensure total length is reasonable
        if len(filename_base) > 200:
            filename_base = filename_base[:200]
        
        return f"{filename_base}{file_ext}"
    
    def download_attachment(self, email: Dict[str, Any], attachment: Dict[str, Any]) -> str:
        """Download a specific attachment"""
        try:
            # Generate filename
            new_filename = self.generate_filename(email, attachment)
            file_path = self.download_dir / new_filename
            
            # Check if file already exists
            if file_path.exists():
                logger.info(f"File already exists: {new_filename}")
                return str(file_path)
            
            # Get attachment data from Gmail API
            message_id = email.get('uid')  # Gmail API uses 'id' field
            attachment_id = attachment.get('attachment_id')
            
            # If no attachment_id, try to get it from the attachment path
            if not attachment_id:
                # If we have the attachment saved locally already, copy it
                local_path = attachment.get('path')
                if local_path and Path(local_path).exists():
                    # Copy from local path to new organized location
                    with open(local_path, 'rb') as src:
                        with open(file_path, 'wb') as dst:
                            dst.write(src.read())
                    
                    logger.success(f"Copied from local: {new_filename}")
                    
                    # Create metadata file
                    metadata = {
                        'original_filename': attachment.get('filename'),
                        'original_path': local_path,
                        'email_uid': message_id,
                        'email_subject': email.get('subject'),
                        'email_sender': email.get('from'),
                        'email_date': email.get('date'),
                        'download_date': datetime.now().isoformat(),
                        'file_size': attachment.get('size', 0),
                        'mime_type': attachment.get('content_type', attachment.get('mime_type'))
                    }
                    
                    metadata_path = file_path.with_suffix(file_path.suffix + '.meta.json')
                    with open(metadata_path, 'w', encoding='utf-8') as f:
                        json.dump(metadata, f, indent=2, ensure_ascii=False)
                    
                    return str(file_path)
                else:
                    logger.error(f"No attachment_id and no local path for {attachment.get('filename')}")
                    return None
            
            # Use Gmail API to download attachment directly
            service = self.gmail_interface._authenticate_gmail_api()
            
            # Get attachment data
            attachment_data = service.users().messages().attachments().get(
                userId='me',
                messageId=message_id,
                id=attachment_id
            ).execute()
            
            # Decode base64 data
            file_data = base64.urlsafe_b64decode(attachment_data['data'])
            
            # Write to file
            with open(file_path, 'wb') as f:
                f.write(file_data)
            
            logger.success(f"Downloaded: {new_filename}")
            
            # Create metadata file
            metadata = {
                'original_filename': attachment.get('filename'),
                'email_uid': message_id,
                'email_subject': email.get('subject'),
                'email_sender': email.get('from'),
                'email_date': email.get('date'),
                'download_date': datetime.now().isoformat(),
                'file_size': attachment.get('size', len(file_data)),
                'mime_type': attachment.get('content_type', attachment.get('mime_type'))
            }
            
            metadata_path = file_path.with_suffix(file_path.suffix + '.meta.json')
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            return str(file_path)
            
        except Exception as e:
            logger.error(f"Failed to download {attachment.get('filename')}: {e}")
            return None
    
    def find_invoice_emails(self, classification_file: str = None) -> List[Dict[str, Any]]:
        """Find emails classified as invoices with attachments"""
        if classification_file is None:
            today = datetime.now().strftime("%Y%m%d")
            classification_file = Path("email_attachments") / f"{today}_email_classification.json"
        
        try:
            with open(classification_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            invoice_emails = []
            
            # Look through detailed classifications
            for sender, sender_data in data.get('detailed_classifications', {}).items():
                # Check if sender has invoice emails with attachments
                if 'invoice' in sender_data.get('types', {}):
                    invoice_type_data = sender_data['types']['invoice']
                    for email in invoice_type_data.get('emails', []):
                        if email.get('has_attachments'):
                            invoice_emails.append(email)
                
                # Also check emails with attachments that might be invoices
                if 'has_attachments' in sender_data.get('types', {}):
                    attachment_emails = sender_data['types']['has_attachments']['emails']
                    for email in attachment_emails:
                        # Additional checks for invoice-like content
                        subject = email.get('subject', '').lower()
                        if any(keyword in subject for keyword in ['invoice', 'bill', 'payment', 'statement', 'receipt']):
                            if email not in invoice_emails:  # Avoid duplicates
                                invoice_emails.append(email)
            
            logger.info(f"Found {len(invoice_emails)} potential invoice emails with attachments")
            return invoice_emails
            
        except Exception as e:
            logger.error(f"Failed to load classification data: {e}")
            return []
    
    def download_invoice_attachments(self, classification_file: str = None) -> Dict[str, Any]:
        """Download all invoice attachments"""
        logger.info("Starting invoice attachment download process")
        
        # Find invoice emails
        invoice_emails = self.find_invoice_emails(classification_file)
        
        if not invoice_emails:
            logger.warning("No invoice emails with attachments found")
            return {
                'total_emails': 0,
                'total_attachments': 0,
                'downloaded_files': [],
                'errors': []
            }
        
        # Load full email data to get attachment details
        today = datetime.now().strftime("%Y%m%d")
        summary_file = Path("email_attachments") / f"{today}_email_summary.json"
        
        try:
            with open(summary_file, 'r', encoding='utf-8') as f:
                summary_data = json.load(f)
            full_emails = {email['uid']: email for email in summary_data.get('emails', [])}
        except Exception as e:
            logger.error(f"Failed to load email summary data: {e}")
            return {'error': f"Failed to load email data: {e}"}
        
        results = {
            'total_emails': len(invoice_emails),
            'total_attachments': 0,
            'downloaded_files': [],
            'errors': []
        }
        
        for invoice_email in invoice_emails:
            email_uid = invoice_email.get('uid')
            full_email = full_emails.get(email_uid)
            
            if not full_email:
                error_msg = f"Could not find full email data for UID {email_uid}"
                logger.error(error_msg)
                results['errors'].append(error_msg)
                continue
            
            # Process attachments
            attachments = full_email.get('attachment_details', [])
            for attachment in attachments:
                # Check if this looks like an invoice
                if self.is_invoice_attachment(attachment, full_email):
                    results['total_attachments'] += 1
                    
                    downloaded_path = self.download_attachment(full_email, attachment)
                    if downloaded_path:
                        results['downloaded_files'].append({
                            'file_path': downloaded_path,
                            'original_filename': attachment.get('filename'),
                            'email_subject': full_email.get('subject'),
                            'email_sender': full_email.get('from'),
                            'email_date': full_email.get('date')
                        })
                    else:
                        error_msg = f"Failed to download {attachment.get('filename')} from {full_email.get('subject')}"
                        results['errors'].append(error_msg)
        
        logger.info(f"Download complete: {len(results['downloaded_files'])} files downloaded")
        return results


def main():
    """Main function to run invoice attachment download"""
    logger.info("Starting invoice attachment downloader")
    
    try:
        # Initialize downloader
        downloader = InvoiceAttachmentDownloader()
        
        print(f"Download directory: {downloader.download_dir}")
        print("Searching for invoice attachments...")
        
        # Download attachments
        results = downloader.download_invoice_attachments()
        
        if 'error' in results:
            print(f"Error: {results['error']}")
            return
        
        # Print results
        print("\n" + "="*60)
        print("INVOICE ATTACHMENT DOWNLOAD RESULTS")
        print("="*60)
        print(f"Emails processed: {results['total_emails']}")
        print(f"Attachments found: {results['total_attachments']}")
        print(f"Files downloaded: {len(results['downloaded_files'])}")
        print(f"Errors: {len(results['errors'])}")
        
        if results['downloaded_files']:
            print("\nDOWNLOADED FILES:")
            print("-" * 40)
            for file_info in results['downloaded_files']:
                file_path = Path(file_info['file_path'])
                print(f"* {file_path.name}")
                print(f"  From: {file_info['email_sender']}")
                print(f"  Subject: {file_info['email_subject']}")
                print(f"  Date: {file_info['email_date'][:10]}")
                print()
        
        if results['errors']:
            print("\nERRORS:")
            print("-" * 20)
            for error in results['errors']:
                print(f"* {error}")
        
        print("\nDownload complete!")
        print(f"Files saved to: {downloader.download_dir}")
        
    except Exception as e:
        logger.error(f"Download process failed: {e}")
        print(f"Download failed: {e}")
        raise


if __name__ == "__main__":
    main()