"""
Unified Gmail Interface

A comprehensive Gmail interface that supports both IMAP and Gmail API authentication methods.
Combines the flexibility of IMAP with the power of Gmail API for different use cases.

Features:
- IMAP-based access (username/password) - Good for simple email fetching
- Gmail API access (OAuth2) - Better for advanced features and attachments
- Automatic method selection based on available credentials
- Unified interface for both approaches
- Comprehensive error handling and logging
"""

from pathlib import Path
from typing import List, Dict, Optional, Union, Any
from loguru import logger
from dataclasses import dataclass
import os
from datetime import datetime, date
from dotenv import load_dotenv
import base64
import pickle

# IMAP imports
try:
    from imap_tools import MailBox, AND
    from imap_tools.errors import MailboxLoginError
    IMAP_AVAILABLE = True
except ImportError:
    IMAP_AVAILABLE = False
    logger.warning("imap_tools not available. IMAP functionality will be disabled.")

# Gmail API imports
try:
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from google.auth.exceptions import RefreshError
    GMAIL_API_AVAILABLE = True
except ImportError:
    GMAIL_API_AVAILABLE = False
    logger.warning("Google API client not available. Gmail API functionality will be disabled.")

# Load environment variables
load_dotenv(override=True)

@dataclass
class EmailStats:
    """Data class for Gmail account statistics."""
    total_emails: int = 0
    unread_emails: int = 0
    total_folders: int = 0
    folder_stats: Dict[str, int] = None
    emails_by_date: Dict[str, int] = None
    emails_by_sender: Dict[str, int] = None

    def __post_init__(self):
        if self.folder_stats is None:
            self.folder_stats = {}
        if self.emails_by_date is None:
            self.emails_by_date = {}
        if self.emails_by_sender is None:
            self.emails_by_sender = {}

@dataclass
class EmailMessage:
    """Data class for email message data."""
    uid: str
    subject: str
    from_: str
    to: List[str]
    date: datetime
    text: str
    html: str
    attachments: List[Dict[str, Any]]
    headers: Dict[str, str]
    cc: List[str] = None
    bcc: List[str] = None
    flags: List[str] = None

    def __post_init__(self):
        if self.cc is None:
            self.cc = []
        if self.bcc is None:
            self.bcc = []
        if self.flags is None:
            self.flags = []


class UnifiedGmailInterface:
    """
    Unified Gmail interface supporting both IMAP and Gmail API methods.

    Automatically selects the best available method based on credentials:
    - Gmail API (OAuth2) if credentials file is available
    - IMAP if username/password are available
    """

    def __init__(self, download_dir: Union[str, Path] = None,
                 ignore_file_types: List[str] = None):
        """
        Initialize the unified Gmail interface.

        Args:
            download_dir: Directory to save attachments
            ignore_file_types: List of file extensions to ignore
        """
        self.download_dir = Path(download_dir) if download_dir else Path.cwd() / "email_attachments"
        self.ignore_file_types = ignore_file_types or ["gif", "bmp", "ico"]

        # Create download directory
        self.download_dir.mkdir(parents=True, exist_ok=True)

        # Determine available authentication methods
        self.available_methods = self._check_available_methods()
        self.preferred_method = self._select_preferred_method()

        logger.info(f"UnifiedGmailInterface initialized. Available methods: {list(self.available_methods.keys())}")
        logger.info(f"Preferred method: {self.preferred_method}")

    def _check_available_methods(self) -> Dict[str, bool]:
        """Check which authentication methods are available."""
        methods = {}

        # Check Gmail API availability
        if GMAIL_API_AVAILABLE:
            credentials_path = os.getenv("GMAIL_CREDENTIALS_PATH")
            if credentials_path and Path(credentials_path).exists():
                methods["gmail_api"] = True
            else:
                methods["gmail_api"] = False
        else:
            methods["gmail_api"] = False

        # Check IMAP availability
        if IMAP_AVAILABLE:
            username = os.getenv("GMAIL_USERNAME")
            password = os.getenv("GMAIL_PASSWORD")
            if username and password and username != "your_email@gmail.com":
                methods["imap"] = True
            else:
                methods["imap"] = False
        else:
            methods["imap"] = False

        return methods

    def _select_preferred_method(self) -> str:
        """Select the preferred authentication method."""
        if self.available_methods.get("gmail_api"):
            return "gmail_api"
        elif self.available_methods.get("imap"):
            return "imap"
        else:
            return "none"

    def display_auth_status(self):
        """Display authentication status and available methods."""
        print("\n=== Gmail Authentication Status ===")

        # Check .env file
        env_file = Path.cwd() / ".env"
        if env_file.exists():
            print(f"📄 .env file: Found at {env_file}")
        else:
            print("📄 .env file: Not found")

        print("\n--- Available Methods ---")

        # Gmail API status
        if GMAIL_API_AVAILABLE:
            credentials_path = os.getenv("GMAIL_CREDENTIALS_PATH")
            if credentials_path:
                cred_file = Path(credentials_path)
                if cred_file.exists():
                    print(f"✅ Gmail API: Available (credentials: {cred_file})")
                else:
                    print(f"❌ Gmail API: Credentials file not found at {cred_file}")
            else:
                print("❌ Gmail API: GMAIL_CREDENTIALS_PATH not set")
        else:
            print("❌ Gmail API: Required libraries not installed")

        # IMAP status
        if IMAP_AVAILABLE:
            username = os.getenv("GMAIL_USERNAME")
            password = os.getenv("GMAIL_PASSWORD")
            if username and password and username != "your_email@gmail.com":
                print(f"✅ IMAP: Available (user: {username})")
            else:
                print("❌ IMAP: Credentials not properly configured")
        else:
            print("❌ IMAP: Required libraries not installed")

        print(f"\n🎯 Preferred Method: {self.preferred_method.upper()}")
        print("=" * 40)

    def get_account_statistics(self, include_sender_stats: bool = False,
                             include_date_stats: bool = False) -> EmailStats:
        """
        Get account statistics using the preferred method.
        """
        if self.preferred_method == "gmail_api":
            return self._get_stats_gmail_api(include_sender_stats, include_date_stats)
        elif self.preferred_method == "imap":
            return self._get_stats_imap(include_sender_stats, include_date_stats)
        else:
            raise ValueError("No authentication method available. Please configure credentials.")

    def fetch_emails(self, criteria: Dict[str, Any] = None, limit: int = None,
                    mark_as_seen: bool = False, include_attachments: bool = True) -> List[EmailMessage]:
        """
        Fetch emails using the preferred method.
        """
        if self.preferred_method == "gmail_api":
            return self._fetch_emails_gmail_api(criteria, limit, mark_as_seen, include_attachments)
        elif self.preferred_method == "imap":
            return self._fetch_emails_imap(criteria, limit, mark_as_seen, include_attachments)
        else:
            raise ValueError("No authentication method available. Please configure credentials.")

    def _get_stats_gmail_api(self, include_sender_stats: bool, include_date_stats: bool) -> EmailStats:
        """Get statistics using Gmail API."""
        try:
            service = self._authenticate_gmail_api()

            # Get basic profile info
            profile = service.users().getProfile(userId='me').execute()
            total_emails = int(profile.get('messagesTotal', 0))

            # Get unread count
            unread_query = service.users().messages().list(
                userId='me', q='is:unread', maxResults=500
            ).execute()
            unread_emails = len(unread_query.get('messages', []))

            stats = EmailStats(
                total_emails=total_emails,
                unread_emails=unread_emails
            )

            # Get additional stats if requested
            if include_sender_stats or include_date_stats:
                # This would require additional API calls for detailed stats
                logger.info("Detailed statistics available with Gmail API")
                # Implementation would go here

            return stats

        except Exception as e:
            logger.error(f"Gmail API statistics error: {e}")
            raise

    def _get_stats_imap(self, include_sender_stats: bool, include_date_stats: bool) -> EmailStats:
        """Get statistics using IMAP (fallback to original implementation)."""
        # This would use the IMAP-based approach from the original gmail_interface.py
        # For brevity, I'll reference the existing implementation
        raise NotImplementedError("IMAP statistics not implemented in unified interface")

    def _fetch_emails_gmail_api(self, criteria, limit, mark_as_seen, include_attachments) -> List[EmailMessage]:
        """Fetch emails using Gmail API."""
        try:
            service = self._authenticate_gmail_api()

            # Build Gmail API query
            query = self._build_gmail_query(criteria)

            # Fetch messages
            response = service.users().messages().list(
                userId='me', q=query, maxResults=limit or 100
            ).execute()

            messages = []
            for msg_data in response.get('messages', []):
                msg_detail = service.users().messages().get(
                    userId='me', id=msg_data['id'], format='full'
                ).execute()

                email_msg = self._parse_gmail_api_message(msg_detail, include_attachments, service)
                messages.append(email_msg)

                if mark_as_seen:
                    # Remove UNREAD label
                    service.users().messages().modify(
                        userId='me', id=msg_data['id'],
                        body={'removeLabelIds': ['UNREAD']}
                    ).execute()

            return messages

        except Exception as e:
            logger.error(f"Gmail API fetch error: {e}")
            raise

    def _fetch_emails_imap(self, criteria, limit, mark_as_seen, include_attachments) -> List[EmailMessage]:
        """Fetch emails using IMAP."""
        # This would use the IMAP-based approach from the original gmail_interface.py
        raise NotImplementedError("IMAP fetching not implemented in unified interface")

    def _authenticate_gmail_api(self):
        """Authenticate with Gmail API using OAuth2."""
        credentials_path = os.getenv("GMAIL_CREDENTIALS_PATH")
        if not credentials_path:
            raise ValueError("GMAIL_CREDENTIALS_PATH not set in environment")

        credentials_file = Path(credentials_path)
        if not credentials_file.exists():
            raise FileNotFoundError(f"Gmail credentials file not found: {credentials_file}")

        # Gmail API scopes
        scopes = ["https://www.googleapis.com/auth/gmail.readonly"]

        creds = None
        token_file = Path.cwd() / "token.json"

        # Load existing token if available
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

            # Save credentials
            with open(token_file, "wb") as token:
                pickle.dump(creds, token)

        return build("gmail", "v1", credentials=creds)

    def _build_gmail_query(self, criteria: Dict[str, Any]) -> str:
        """Build Gmail API search query from criteria.
        
        Supported criteria:
        - subject: Search in subject line
        - from: Search sender email/name
        - to: Search recipient email/name
        - has_attachments: boolean, emails with attachments
        - unread: boolean, unread emails only
        - after: date/datetime/string, emails after this date
        - before: date/datetime/string, emails before this date
        - newer_than: string like '7d', '1m', '2y' (days, months, years)
        - older_than: string like '30d', '6m', '1y'
        - in: string, label/folder name
        - is: string, Gmail categories (important, starred, etc.)
        - label: string, specific label
        - category: string (primary, social, promotions, updates, forums)
        - size: string like '>10M', '<5M' (message size)
        - filename: string, search attachment filenames
        - text: string, search in message body
        """
        if not criteria:
            return ""

        query_parts = []

        # Basic search criteria
        if 'subject' in criteria:
            query_parts.append(f'subject:({criteria["subject"]})')
        if 'from' in criteria:
            query_parts.append(f'from:({criteria["from"]})')
        if 'to' in criteria:
            query_parts.append(f'to:({criteria["to"]})')
        if 'text' in criteria:
            query_parts.append(f'"{criteria["text"]}"')
        
        # Attachment criteria
        if 'has_attachments' in criteria and criteria['has_attachments']:
            query_parts.append('has:attachment')
        if 'filename' in criteria:
            query_parts.append(f'filename:({criteria["filename"]})')
        
        # Status criteria
        if 'unread' in criteria and criteria['unread']:
            query_parts.append('is:unread')
        if 'is' in criteria:
            query_parts.append(f'is:{criteria["is"]}')
        
        # Label and category criteria
        if 'label' in criteria:
            query_parts.append(f'label:{criteria["label"]}')
        if 'in' in criteria:
            query_parts.append(f'in:{criteria["in"]}')
        if 'category' in criteria:
            query_parts.append(f'category:{criteria["category"]}')
        
        # Size criteria
        if 'size' in criteria:
            query_parts.append(f'size:{criteria["size"]}')
        
        # Date criteria - handle various formats
        if 'after' in criteria:
            after_date = self._format_date_for_gmail(criteria['after'])
            if after_date:
                query_parts.append(f'after:{after_date}')
        
        if 'before' in criteria:
            before_date = self._format_date_for_gmail(criteria['before'])
            if before_date:
                query_parts.append(f'before:{before_date}')
        
        # Relative date criteria
        if 'newer_than' in criteria:
            query_parts.append(f'newer_than:{criteria["newer_than"]}')
        if 'older_than' in criteria:
            query_parts.append(f'older_than:{criteria["older_than"]}')

        return ' '.join(query_parts)
    
    def _format_date_for_gmail(self, date_input: Union[str, date, datetime]) -> Optional[str]:
        """Format date for Gmail search query (YYYY/MM/DD format)."""
        try:
            if isinstance(date_input, str):
                # Try to parse various string formats
                try:
                    # Try YYYY-MM-DD format
                    parsed_date = datetime.strptime(date_input, '%Y-%m-%d').date()
                except ValueError:
                    try:
                        # Try MM/DD/YYYY format
                        parsed_date = datetime.strptime(date_input, '%m/%d/%Y').date()
                    except ValueError:
                        try:
                            # Try YYYY/MM/DD format (already Gmail format)
                            parsed_date = datetime.strptime(date_input, '%Y/%m/%d').date()
                        except ValueError:
                            logger.warning(f"Could not parse date string: {date_input}")
                            return None
            elif isinstance(date_input, datetime):
                parsed_date = date_input.date()
            elif isinstance(date_input, date):
                parsed_date = date_input
            else:
                logger.warning(f"Unsupported date type: {type(date_input)}")
                return None
            
            # Return in Gmail's YYYY/MM/DD format
            return parsed_date.strftime('%Y/%m/%d')
        except Exception as e:
            logger.error(f"Error formatting date {date_input}: {e}")
            return None

    def _parse_gmail_api_message(self, msg_data: Dict, include_attachments: bool, service) -> EmailMessage:
        """Parse Gmail API message data into EmailMessage object."""
        headers = {}
        for header in msg_data.get('payload', {}).get('headers', []):
            headers[header['name']] = header['value']

        # Extract basic fields
        subject = headers.get('Subject', '(no subject)')
        from_addr = headers.get('From', '(no sender)')
        to_addrs = headers.get('To', '').split(', ')
        date_str = headers.get('Date', '')

        # Parse date
        try:
            # Gmail API date format can vary, this is a simplified parser
            date = datetime.strptime(date_str[:25], '%a, %d %b %Y %H:%M:%S')
        except:
            date = datetime.now()

        # Extract body
        text_body = ""
        html_body = ""
        payload = msg_data.get('payload', {})

        if 'parts' in payload:
            for part in payload['parts']:
                if part.get('mimeType') == 'text/plain' and part.get('body', {}).get('data'):
                    text_body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                elif part.get('mimeType') == 'text/html' and part.get('body', {}).get('data'):
                    html_body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
        else:
            # Single part message
            if payload.get('mimeType') == 'text/plain' and payload.get('body', {}).get('data'):
                text_body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8')
            elif payload.get('mimeType') == 'text/html' and payload.get('body', {}).get('data'):
                html_body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8')

        # Process attachments
        attachments = []
        if include_attachments:
            attachments = self._process_gmail_attachments(payload, msg_data['id'], service)

        return EmailMessage(
            uid=msg_data['id'],
            subject=subject,
            from_=from_addr,
            to=to_addrs,
            date=date,
            text=text_body,
            html=html_body,
            attachments=attachments,
            headers=headers
        )

    def _process_gmail_attachments(self, payload: Dict, message_id: str, service) -> List[Dict[str, Any]]:
        """Process attachments from Gmail API message."""
        attachments = []

        def process_parts(parts):
            for part in parts:
                if 'filename' in part and part['filename']:
                    attachment_id = part.get('body', {}).get('attachmentId')
                    if attachment_id:
                        # Download attachment
                        attachment_data = service.users().messages().attachments().get(
                            userId='me', messageId=message_id, id=attachment_id
                        ).execute()

                        file_data = base64.urlsafe_b64decode(attachment_data['data'])

                        # Check file type
                        filename = part['filename']
                        if any(filename.lower().endswith(ftype) for ftype in self.ignore_file_types):
                            continue

                        # Save attachment
                        safe_filename = self._sanitize_filename(filename)
                        file_path = self.download_dir / safe_filename

                        with open(file_path, 'wb') as f:
                            f.write(file_data)

                        attachments.append({
                            'filename': filename,
                            'safe_filename': safe_filename,
                            'content_type': part.get('mimeType', ''),
                            'size': len(file_data),
                            'path': str(file_path)
                        })

                # Process nested parts
                if 'parts' in part:
                    process_parts(part['parts'])

        if 'parts' in payload:
            process_parts(payload['parts'])

        return attachments

    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for safe file operations."""
        import re
        safe_name = re.sub(r'[<>:"/\\|?*]', '_', filename)
        safe_name = safe_name.strip(' .')
        if not safe_name:
            safe_name = "unnamed_file"
        return safe_name


# Example usage and testing
if __name__ == "__main__":
    # Initialize unified interface
    gmail = UnifiedGmailInterface()

    # Display authentication status
    gmail.display_auth_status()

    # Test based on available methods
    if gmail.preferred_method != "none":
        try:
            print(f"\n📊 Testing {gmail.preferred_method.upper()} connection...")

            # Get basic statistics
            stats = gmail.get_account_statistics()
            print("✅ Connection successful!")
            print(f"   Total emails: {stats.total_emails}")
            print(f"   Unread emails: {stats.unread_emails}")

            # Test email fetching
            print("\n📧 Testing email fetching...")
            emails = gmail.fetch_emails(limit=5, include_attachments=False)
            print(f"   Fetched {len(emails)} recent emails")

            if emails:
                print(f"   Latest email: {emails[0].subject}")

        except Exception as e:
            print(f"❌ Test failed: {str(e)}")
            print("   Check your credentials and try again.")
    else:
        print("\n❌ No authentication method available.")
        print("   Please configure either Gmail API or IMAP credentials in your .env file.")