#!/usr/bin/env python3
"""
Email Classification Viewer
A simple script to view and search email classification results.
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any


def load_classification_data(file_path: str = None) -> Dict[str, Any]:
    """Load classification data from JSON file"""
    if file_path is None:
        today = datetime.now().strftime("%Y%m%d")
        file_path = Path("email_attachments") / f"{today}_email_classification.json"
    
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def list_senders(data: Dict[str, Any], limit: int = None):
    """List all senders sorted by email count"""
    print("\nSENDERS BY EMAIL COUNT:")
    print("-" * 80)
    
    senders = data['sender_summary'].items()
    sorted_senders = sorted(senders, key=lambda x: x[1]['total_emails'], reverse=True)
    
    if limit:
        sorted_senders = sorted_senders[:limit]
    
    for i, (sender, info) in enumerate(sorted_senders, 1):
        print(f"{i:3d}. {sender[:60]:60} {info['total_emails']:3d} emails")


def show_sender_details(data: Dict[str, Any], sender_name: str):
    """Show detailed breakdown for a specific sender"""
    classifications = data.get('detailed_classifications', {})
    
    # Find sender (case-insensitive partial match)
    matching_senders = [s for s in classifications.keys() 
                       if sender_name.lower() in s.lower()]
    
    if not matching_senders:
        print(f"No sender found matching '{sender_name}'")
        return
    
    if len(matching_senders) > 1:
        print(f"Multiple senders found matching '{sender_name}':")
        for i, sender in enumerate(matching_senders, 1):
            sender_info = data['sender_summary'][sender]
            print(f"{i:2d}. {sender} ({sender_info['total_emails']} emails)")
        return
    
    sender = matching_senders[0]
    sender_data = classifications[sender]
    sender_summary = data['sender_summary'][sender]
    
    print(f"\nSENDER: {sender}")
    print("=" * 80)
    print(f"Total Emails: {sender_data['total_emails']}")
    print(f"Domains: {', '.join(sender_summary['domains'])}")
    
    print("\nEMAIL TYPES:")
    print("-" * 40)
    
    for email_type, type_data in sender_data['types'].items():
        count = type_data['count']
        print(f"\n{email_type.upper()} ({count} emails)")
        print("-" * 30)
        
        # Show recent emails for this type
        for email in type_data['emails'][:5]:  # Show first 5
            date_str = email.get('date', 'No date')[:16] if email.get('date') else 'No date'
            subject = email.get('subject', 'No subject')[:50]
            attachments = f" [ATT:{email.get('attachment_count', 0)}]" if email.get('has_attachments') else ""
            print(f"  • {date_str} - {subject}{attachments}")
        
        if count > 5:
            print(f"  ... and {count - 5} more emails")


def list_email_types(data: Dict[str, Any]):
    """List all email types and their counts"""
    print("\nEMAIL TYPES:")
    print("-" * 50)
    
    type_summary = data['type_summary']
    sorted_types = sorted(type_summary.items(), key=lambda x: x[1], reverse=True)
    
    for email_type, count in sorted_types:
        print(f"{email_type:25} {count:5} emails")


def search_by_type(data: Dict[str, Any], email_type: str):
    """Show all senders that have emails of a specific type"""
    print(f"\nSENDERS WITH '{email_type.upper()}' EMAILS:")
    print("-" * 80)
    
    matching_senders = []
    classifications = data.get('detailed_classifications', {})
    
    for sender, sender_data in classifications.items():
        if email_type.lower() in [t.lower() for t in sender_data['types'].keys()]:
            # Find the exact type match (case-insensitive)
            type_match = next(t for t in sender_data['types'].keys() 
                            if t.lower() == email_type.lower())
            count = sender_data['types'][type_match]['count']
            matching_senders.append((sender, count))
    
    if not matching_senders:
        print(f"No senders found with '{email_type}' emails")
        return
    
    # Sort by count
    matching_senders.sort(key=lambda x: x[1], reverse=True)
    
    for i, (sender, count) in enumerate(matching_senders, 1):
        total_emails = data['sender_summary'][sender]['total_emails']
        percentage = (count / total_emails) * 100
        print(f"{i:3d}. {sender[:50]:50} {count:3d}/{total_emails:3d} ({percentage:5.1f}%)")


def interactive_mode(data: Dict[str, Any]):
    """Interactive mode for exploring classification data"""
    print("\n🎯 INTERACTIVE EMAIL CLASSIFICATION EXPLORER")
    print("=" * 80)
    print("Commands:")
    print("  senders [N]       - List top N senders (default: all)")
    print("  sender <name>     - Show details for sender (partial name match)")
    print("  types             - List all email types")
    print("  type <type>       - Show senders with specific email type")
    print("  summary           - Show classification summary")
    print("  quit / exit       - Exit interactive mode")
    print("-" * 80)
    
    while True:
        try:
            command = input("\n📧 > ").strip()
            
            if command.lower() in ['quit', 'exit', 'q']:
                break
            elif command == '':
                continue
            elif command.startswith('senders'):
                parts = command.split()
                limit = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
                list_senders(data, limit)
            elif command.startswith('sender '):
                sender_name = command[7:].strip()
                show_sender_details(data, sender_name)
            elif command == 'types':
                list_email_types(data)
            elif command.startswith('type '):
                email_type = command[5:].strip()
                search_by_type(data, email_type)
            elif command == 'summary':
                show_summary(data)
            else:
                print("❌ Unknown command. Type 'quit' to exit.")
                
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print("\n👋 Goodbye!")


def show_summary(data: Dict[str, Any]):
    """Show classification summary"""
    print("\n📊 CLASSIFICATION SUMMARY:")
    print("=" * 50)
    print(f"Total Emails: {data['total_emails']}")
    print(f"Total Senders: {data['total_senders']}")
    print(f"Generated: {data['generation_timestamp'][:19]}")
    
    # Quick stats
    type_summary = data['type_summary']
    print(f"\nMost common type: {max(type_summary.items(), key=lambda x: x[1])[0]}")
    
    attachments = type_summary.get('has_attachments', 0)
    no_attachments = type_summary.get('no_attachments', 0)
    attachment_rate = (attachments / (attachments + no_attachments)) * 100 if (attachments + no_attachments) > 0 else 0
    print(f"Attachment rate: {attachment_rate:.1f}% ({attachments}/{attachments + no_attachments})")


def main():
    """Main function"""
    try:
        data = load_classification_data()
    except FileNotFoundError:
        print("❌ Classification file not found. Please run email_classifier.py first.")
        return
    except Exception as e:
        print(f"❌ Error loading classification data: {e}")
        return
    
    # Check command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'senders':
            limit = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else None
            list_senders(data, limit)
        elif command == 'types':
            list_email_types(data)
        elif command == 'summary':
            show_summary(data)
        elif command == 'sender' and len(sys.argv) > 2:
            sender_name = ' '.join(sys.argv[2:])
            show_sender_details(data, sender_name)
        elif command == 'type' and len(sys.argv) > 2:
            email_type = ' '.join(sys.argv[2:])
            search_by_type(data, email_type)
        else:
            print("❌ Invalid command. Use: senders, types, summary, sender <name>, or type <type>")
    else:
        # No arguments - show summary and enter interactive mode
        show_summary(data)
        interactive_mode(data)


if __name__ == "__main__":
    main()