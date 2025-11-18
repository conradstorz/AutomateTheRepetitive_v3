#!/usr/bin/env python3
"""
Email Search Tool
Command-line tool for searching emails with various criteria
"""

import argparse

from libraries.unified_gmail_interface import UnifiedGmailInterface
from loguru import logger


def parse_search_criteria(criteria_string: str) -> dict:
    """Parse command-line search criteria string into dictionary"""
    criteria = {}
    
    if not criteria_string:
        return criteria
    
    # Split by spaces, but preserve quoted strings
    parts = []
    current_part = ""
    in_quotes = False
    
    for char in criteria_string:
        if char == '"' and not in_quotes:
            in_quotes = True
        elif char == '"' and in_quotes:
            in_quotes = False
        elif char == ' ' and not in_quotes:
            if current_part:
                parts.append(current_part)
                current_part = ""
            continue
        current_part += char
    
    if current_part:
        parts.append(current_part)
    
    # Parse each part as key:value
    for part in parts:
        if ':' in part:
            key, value = part.split(':', 1)
            key = key.strip()
            value = value.strip().strip('"')
            
            # Handle boolean values
            if value.lower() in ['true', 'yes', '1']:
                value = True
            elif value.lower() in ['false', 'no', '0']:
                value = False
            
            criteria[key] = value
    
    return criteria


def main():
    """Main function with argument parsing"""
    
    parser = argparse.ArgumentParser(
        description="Search Gmail with advanced criteria",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s "subject:invoice newer_than:7d"
  %(prog)s "from:noreply has_attachments:true"
  %(prog)s "after:2025-09-01 before:2025-09-21"
  %(prog)s "size:>5M category:primary"

Available criteria:
  subject, from, to, text, filename
  after, before, newer_than, older_than
  has_attachments, unread, size
  category, label, is

Date formats:
  after/before: YYYY-MM-DD, MM/DD/YYYY, or YYYY/MM/DD
  newer_than/older_than: Nd (days), Nm (months), Ny (years)
  
Size formats:
  >10M, <5M, >1G (M=megabytes, G=gigabytes)
"""
    )
    
    parser.add_argument(
        'criteria', 
        nargs='?',
        help='Search criteria as "key:value key2:value2"'
    )
    parser.add_argument(
        '-l', '--limit',
        type=int,
        default=20,
        help='Maximum number of emails to return (default: 20)'
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Show detailed email information'
    )
    parser.add_argument(
        '--query-only',
        action='store_true',
        help='Show Gmail query without executing search'
    )
    parser.add_argument(
        '--examples',
        action='store_true',
        help='Show example searches'
    )
    
    args = parser.parse_args()
    
    if args.examples:
        print("Email Search Examples:")
        print("=" * 30)
        examples = [
            ("Recent invoices", "subject:invoice newer_than:30d"),
            ("Large attachments", "has_attachments:true size:>5M"),
            ("Unread notifications", "from:notifications unread:true"),
            ("Date range search", "after:2025-09-01 before:2025-09-21"),
            ("PDF attachments", "filename:pdf newer_than:7d"),
            ("Important emails", "is:important category:primary"),
            ("Payment emails", "subject:payment from:billing"),
            ("Recent large emails", "size:>10M newer_than:1m")
        ]
        
        for name, criteria in examples:
            print(f"\n{name}:")
            print(f"  {sys.argv[0]} \"{criteria}\"")
        
        return
    
    if not args.criteria:
        parser.print_help()
        return
    
    try:
        # Parse search criteria
        criteria = parse_search_criteria(args.criteria)
        
        if not criteria:
            print("Error: No valid search criteria provided")
            return
        
        # Initialize Gmail interface
        gmail = UnifiedGmailInterface()
        
        # Build and show query
        query = gmail._build_gmail_query(criteria)
        print(f"Search criteria: {criteria}")
        print(f"Gmail query: {query}")
        
        if args.query_only:
            return
        
        print(f"Searching (limit: {args.limit})...")
        print("-" * 50)
        
        # Execute search
        emails = gmail.fetch_emails(criteria=criteria, limit=args.limit)
        
        if not emails:
            print("No emails found matching criteria")
            return
        
        print(f"Found {len(emails)} emails:")
        print()
        
        # Display results
        for i, email in enumerate(emails, 1):
            date_str = email.date.strftime('%Y-%m-%d %H:%M') if email.date else 'Unknown'
            
            if args.verbose:
                print(f"{i:2}. {date_str}")
                print(f"    From: {email.from_}")
                print(f"    Subject: {email.subject}")
                if email.attachments:
                    print(f"    Attachments: {len(email.attachments)}")
                    for att in email.attachments:
                        print(f"      - {att.get('filename', 'Unknown')}")
                print()
            else:
                attachment_info = f" ({len(email.attachments)} attachments)" if email.attachments else ""
                print(f"{i:2}. {date_str} - {email.from_}")
                print(f"    {email.subject}{attachment_info}")
        
        if len(emails) == args.limit:
            print(f"\n(Showing first {args.limit} results. Use --limit to see more)")
        
    except KeyboardInterrupt:
        print("\nSearch cancelled")
    except Exception as e:
        print(f"Error: {e}")
        logger.error(f"Search failed: {e}")


if __name__ == "__main__":
    main()