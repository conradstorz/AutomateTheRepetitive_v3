#!/usr/bin/env python3
"""
Email Analysis Runner
Quick commands to run email analysis tasks.
"""

import subprocess
import sys


def run_command(command: list, description: str, interactive: bool = False):
    """Run a command and handle output"""
    print(f"\n🔄 {description}...")
    print("-" * 60)
    
    try:
        if interactive:
            # For interactive commands, run directly without capturing output
            result = subprocess.run(command, shell=True)
            if result.returncode == 0:
                print(f"✅ {description} completed successfully!")
            else:
                print(f"❌ {description} failed with exit code {result.returncode}")
        else:
            # For non-interactive commands, capture output
            result = subprocess.run(command, capture_output=True, text=True, shell=True)
            if result.returncode == 0:
                print(result.stdout)
                print(f"✅ {description} completed successfully!")
            else:
                print(f"❌ {description} failed!")
                print(f"Error: {result.stderr}")
    except Exception as e:
        print(f"❌ Failed to run command: {e}")


def main():
    """Main function with command-line interface"""
    if len(sys.argv) < 2:
        print("📧 EMAIL ANALYSIS TOOLS")
        print("=" * 50)
        print("Usage: uv run email_analysis.py <command>")
        print("\nAvailable commands:")
        print("  summarize       - Generate email summary (fetch 500 emails)")
        print("  classify        - Classify emails by sender and type")
        print("  view            - Interactive email viewer")
        print("  summary         - Show classification summary")
        print("  senders         - List top senders")
        print("  types           - List email types")
        print("  invoices        - Show senders with invoice emails")
        print("  attachments     - Show senders with attachments")
        print("  automated       - Show automated emails")
        print("  newsletter      - Show newsletter senders")
        print("  download-invoices - Download invoice attachments to Downloads folder")
        print("  search          - Advanced email search with criteria")
        print("  search-demo     - Interactive search demonstration")
        print("  igc-classify    - Classify IGC emails (one-time)")
        print("  igc-smart       - Smart IGC classification with learning")
        print("  igc-feedback    - Provide feedback to improve IGC classification")
        print("  igc-monitor     - Daily IGC email monitoring")
        print("  igc-keywords    - Manage IGC keyword classification rules")
        print("  setup-igc-daily - Setup daily IGC monitoring")
        print("\nExamples:")
        print("  uv run email_analysis.py summarize")
        print("  uv run email_analysis.py classify")
        print("  uv run email_analysis.py view")
        print("  uv run email_analysis.py senders")
        print("  uv run email_analysis.py download-invoices")
        print("  uv run email_analysis.py search")
        print("  uv run email_analysis.py search-demo")
        print("  uv run email_analysis.py igc-classify")
        print("  uv run email_analysis.py igc-smart")
        print("  uv run email_analysis.py igc-keywords")
        print("  uv run email_analysis.py setup-igc-daily")
        return
    
    command = sys.argv[1].lower()
    
    if command == "summarize":
        run_command(["uv", "run", "email_summarizer_500.py"], 
                   "Generating email summary")
        
    elif command == "classify":
        run_command(["uv", "run", "email_classifier.py"], 
                   "Classifying emails")
        
    elif command == "view":
        run_command(["uv", "run", "email_viewer.py"], 
                   "Starting interactive email viewer", interactive=True)
        
    elif command == "summary":
        run_command(["uv", "run", "email_viewer.py", "summary"], 
                   "Showing classification summary")
        
    elif command == "senders":
        limit = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2].isdigit() else "20"
        run_command(["uv", "run", "email_viewer.py", "senders", limit], 
                   f"Showing top {limit} senders")
        
    elif command == "types":
        run_command(["uv", "run", "email_viewer.py", "types"], 
                   "Showing email types")
        
    elif command == "invoices":
        run_command(["uv", "run", "email_viewer.py", "type", "invoice"], 
                   "Showing senders with invoice emails")
        
    elif command == "attachments":
        run_command(["uv", "run", "email_viewer.py", "type", "has_attachments"], 
                   "Showing senders with attachments")
        
    elif command == "automated":
        run_command(["uv", "run", "email_viewer.py", "type", "automated"], 
                   "Showing automated emails")
        
    elif command == "newsletter":
        run_command(["uv", "run", "email_viewer.py", "type", "newsletter"], 
                   "Showing newsletter senders")
        
    elif command == "download-invoices":
        run_command(["uv", "run", "invoice_downloader.py"], 
                   "Downloading invoice attachments")
    
    elif command == "search":
        print("Advanced Email Search")
        print("=" * 30)
        print("Usage: uv run email_analysis.py search <criteria>")
        print("Example criteria:")
        print("  'subject:invoice newer_than:7d'")
        print("  'from:noreply has_attachments:true'")
        print("  'after:2025-09-01 before:2025-09-21'")
        print("For interactive search, use: uv run email_search_demo.py")
    
    elif command == "search-demo":
        run_command(["uv", "run", "email_search_demo.py"], 
                   "Starting interactive search demo", interactive=True)
    
    elif command == "igc-classify":
        run_command(["uv", "run", "igc_email_classifier.py"], 
                   "Classifying IGC emails (basic)")
    
    elif command == "igc-smart":
        run_command(["uv", "run", "igc_smart_classifier.py"], 
                   "Running smart IGC classification with learning")
    
    elif command == "igc-feedback":
        run_command(["uv", "run", "igc_feedback_interface.py"], 
                   "Starting IGC feedback interface", interactive=True)
    
    elif command == "igc-monitor":
        run_command(["uv", "run", "igc_daily_monitor.py"], 
                   "Running daily IGC monitoring")
    
    elif command == "igc-keywords":
        run_command(["uv", "run", "igc_keyword_editor.py"], 
                   "Starting IGC keyword management", interactive=True)
    
    elif command == "setup-igc-daily":
        run_command(["uv", "run", "igc_daily_monitor.py", "--setup"], 
                   "Setting up daily IGC monitoring")
        
    elif command.startswith("sender"):
        if len(sys.argv) < 3:
            print("❌ Please specify sender name: uv run email_analysis.py sender <name>")
            return
        sender_name = " ".join(sys.argv[2:])
        run_command(["uv", "run", "email_viewer.py", "sender", sender_name], 
                   f"Showing details for sender: {sender_name}")
        
    else:
        print(f"❌ Unknown command: {command}")
        print("Use 'uv run email_analysis.py' to see available commands")


if __name__ == "__main__":
    main()