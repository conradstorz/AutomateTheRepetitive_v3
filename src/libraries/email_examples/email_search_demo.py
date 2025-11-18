#!/usr/bin/env python3
"""
Email Search Demo
Demonstrates the enhanced search capabilities of unified_gmail_interface.py
"""

from datetime import timedelta, date

from libraries.unified_gmail_interface import UnifiedGmailInterface


def demo_search_capabilities():
    """Demonstrate various search capabilities"""
    
    print("Email Search Capabilities Demo")
    print("=" * 50)
    
    # Initialize Gmail interface
    gmail = UnifiedGmailInterface()
    
    print(f"Available methods: {gmail.available_methods}")
    print(f"Preferred method: {gmail.preferred_method}")
    print()
    
    # Demo 1: Search emails from last 7 days with attachments
    print("1. Emails from last 7 days with attachments:")
    print("-" * 40)
    try:
        criteria = {
            'newer_than': '7d',
            'has_attachments': True
        }
        emails = gmail.fetch_emails(criteria=criteria, limit=10)
        print(f"Found {len(emails)} emails with attachments from last 7 days")
        for email in emails[:3]:  # Show first 3
            print(f"  • {email.from_} - {email.subject} ({len(email.attachments)} attachments)")
    except Exception as e:
        print(f"Error: {e}")
    print()
    
    # Demo 2: Search by date range
    print("2. Emails from specific date range (last 30 days):")
    print("-" * 40)
    try:
        end_date = date.today()
        start_date = end_date - timedelta(days=30)
        
        criteria = {
            'after': start_date,
            'before': end_date
        }
        emails = gmail.fetch_emails(criteria=criteria, limit=5)
        print(f"Found {len(emails)} emails between {start_date} and {end_date}")
        for email in emails:
            print(f"  • {email.date.strftime('%Y-%m-%d')} - {email.from_} - {email.subject}")
    except Exception as e:
        print(f"Error: {e}")
    print()
    
    # Demo 3: Search for specific sender with invoices
    print("3. Search for invoice-related emails from specific senders:")
    print("-" * 40)
    try:
        invoice_keywords = ['invoice', 'bill', 'payment', 'receipt']
        for keyword in invoice_keywords[:2]:  # Test first 2 keywords
            criteria = {
                'subject': keyword,
                'newer_than': '30d'
            }
            emails = gmail.fetch_emails(criteria=criteria, limit=3)
            print(f"'{keyword}' emails from last 30 days: {len(emails)}")
            for email in emails:
                print(f"  • {email.from_} - {email.subject}")
    except Exception as e:
        print(f"Error: {e}")
    print()
    
    # Demo 4: Search by size (large emails)
    print("4. Large emails (>5MB) from last week:")
    print("-" * 40)
    try:
        criteria = {
            'size': '>5M',
            'newer_than': '7d'
        }
        emails = gmail.fetch_emails(criteria=criteria, limit=5)
        print(f"Found {len(emails)} large emails from last week")
        for email in emails:
            print(f"  • {email.from_} - {email.subject}")
    except Exception as e:
        print(f"Error: {e}")
    print()
    
    # Demo 5: Search unread emails from specific sender
    print("5. Unread emails from notifications:")
    print("-" * 40)
    try:
        notification_domains = ['notifications', 'noreply', 'alerts']
        for domain in notification_domains[:1]:  # Test first domain
            criteria = {
                'from': domain,
                'unread': True,
                'newer_than': '3d'
            }
            emails = gmail.fetch_emails(criteria=criteria, limit=5)
            print(f"Unread emails from '{domain}' (last 3 days): {len(emails)}")
            for email in emails:
                print(f"  • {email.from_} - {email.subject}")
    except Exception as e:
        print(f"Error: {e}")
    print()


def demo_search_query_building():
    """Demonstrate how search queries are built"""
    
    print("Search Query Building Demo")
    print("=" * 40)
    
    gmail = UnifiedGmailInterface()
    
    # Test various criteria combinations
    test_cases = [
        {
            'name': 'Basic text search',
            'criteria': {'subject': 'invoice', 'from': 'billing@company.com'}
        },
        {
            'name': 'Date range with attachments',
            'criteria': {
                'after': '2025-09-01',
                'before': '2025-09-21',
                'has_attachments': True
            }
        },
        {
            'name': 'Relative dates',
            'criteria': {
                'newer_than': '1m',
                'size': '>10M'
            }
        },
        {
            'name': 'Complex search',
            'criteria': {
                'subject': 'payment',
                'from': 'noreply',
                'newer_than': '7d',
                'has_attachments': True,
                'filename': 'pdf'
            }
        },
        {
            'name': 'Category and label search',
            'criteria': {
                'category': 'primary',
                'is': 'important',
                'newer_than': '2d'
            }
        }
    ]
    
    for test_case in test_cases:
        query = gmail._build_gmail_query(test_case['criteria'])
        print(f"\n{test_case['name']}:")
        print(f"  Criteria: {test_case['criteria']}")
        print(f"  Gmail Query: {query}")


def interactive_search():
    """Interactive search interface"""
    
    print("\nInteractive Email Search")
    print("=" * 30)
    print("Enter search criteria (or 'quit' to exit):")
    print("Available options:")
    print("  subject, from, to, text, filename")
    print("  after, before, newer_than, older_than")
    print("  has_attachments, unread, size")
    print("  category, label, is")
    print()
    print("Format examples:")
    print("  from:watch wes work")
    print("  subject:invoice")
    print("  newer_than:7d")
    print("  has_attachments:true")
    print("  reset (to clear criteria)")
    print()
    
    gmail = UnifiedGmailInterface()
    
    while True:
        try:
            print("Enter criterion (key:value) or 'search'/'reset'/'quit':")
            user_input = input("> ").strip()
            
            if user_input.lower() == 'quit':
                break
            elif user_input.lower() == 'reset':
                # Clear current criteria
                criteria = {}
                print("Criteria cleared.")
            elif user_input.lower() == 'search':
                # Execute search with current criteria
                if 'criteria' in locals() and criteria:
                    print(f"Searching with criteria: {criteria}")
                    query = gmail._build_gmail_query(criteria)
                    print(f"Gmail query: {query}")
                    try:
                        emails = gmail.fetch_emails(criteria=criteria, limit=10)
                        print(f"Found {len(emails)} emails:")
                        for i, email in enumerate(emails, 1):
                            print(f"  {i}. {email.from_} - {email.subject}")
                    except Exception as e:
                        print(f"Search error: {e}")
                else:
                    print("No criteria set. Add some criteria first.")
            elif ':' in user_input:
                # Parse criterion
                key, value = user_input.split(':', 1)
                key = key.strip().strip('\'"')  # Remove quotes from key
                value = value.strip().strip('\'"')  # Remove quotes from value
                
                # Initialize criteria if not exists
                if 'criteria' not in locals():
                    criteria = {}
                
                # Handle boolean values
                if value.lower() in ['true', 'false']:
                    value = value.lower() == 'true'
                
                criteria[key] = value
                query = gmail._build_gmail_query(criteria)
                print(f"Added {key}={value}")
                print(f"Current query: {query}")
            else:
                print("Invalid input. Use format:")
                print("  key:value (e.g., from:sender@example.com)")
                print("  search (to execute search)")
                print("  reset (to clear criteria)")
                print("  quit (to exit)")
                
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")


def main():
    """Main function with menu"""
    
    while True:
        print("\nEmail Search Demo Menu")
        print("=" * 25)
        print("1. Demo search capabilities")
        print("2. Demo query building")
        print("3. Interactive search")
        print("4. Exit")
        
        try:
            choice = input("\nSelect option (1-4): ").strip()
            
            if choice == '1':
                demo_search_capabilities()
            elif choice == '2':
                demo_search_query_building()
            elif choice == '3':
                interactive_search()
            elif choice == '4':
                print("Goodbye!")
                break
            else:
                print("Invalid choice. Please select 1-4.")
                
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    main()