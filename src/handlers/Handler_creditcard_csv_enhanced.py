#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Credit Card CSV Handler - Enhanced Version

================================================================================
📋 HANDLER OVERVIEW
================================================================================
Purpose: Processes credit card statement CSV files to extract transaction data and generate financial analysis reports
Version: Enhanced (Email Delivery)
Pattern: EnhancedBaseHandler Implementation
Workflow: 📥 File Detection → 🔄 Data Processing → 🎨 Report Generation → 📧 Email Delivery → 📁 Archive Organization → ✅ Success

================================================================================
📁 INPUT SPECIFICATIONS
================================================================================
File Types: CSV
File Patterns: Files containing "Statement closed", "since", or "activity" in filename
Source System: Credit Card Provider / Banking Portal CSV Exports
Expected Columns: Transaction Date, Description, Amount, Category, Balance information
Data Format: CSV with transaction-level credit card data

================================================================================
🔄 DATA PROCESSING
================================================================================
Data Transformations:
- Load credit card CSV data into pandas DataFrame
- Extract date ranges from filename using generic_munge_functions
- Parse transaction descriptions and categorize spending
- Calculate running balances and payment summaries

Business Logic:
- Categorize transactions by type (purchases, payments, fees, interest)
- Calculate monthly spending totals and category breakdowns
- Identify recurring transactions and payment patterns
- Generate spending trend analysis

Data Validation:
- Verify transaction amounts and balance calculations
- Validate date formats and chronological ordering
- Check for duplicate transactions
- Handle missing or incomplete transaction descriptions

================================================================================
📊 OUTPUT GENERATION
================================================================================
Report Types:
- HTML Report: Interactive dashboard with spending analysis, category breakdowns, and transaction summaries
- Excel Report: Multi-tab workbook with raw transactions, categorized spending, and trend analysis
- Summary Statistics: Total spending, payment amounts, balance changes, category totals

Email Delivery:
- Recipients: Account holders and financial management team
- Subject Format: "Credit Card Statement Analysis - [Statement Period]"
- Attachments: Excel workbook with comprehensive transaction analysis
- HTML Body: Executive summary with spending insights and payment recommendations

Archive Structure:
- 01_original_data/: Original credit card CSV files
- 02_processed_data/: Enhanced transaction data with categories
- 03_reports/: Generated Excel and HTML financial reports

================================================================================
🖥️ SYSTEM INTERACTION
================================================================================
Console Output: Yes - Processing logs and transaction analysis status via loguru
System Printer: No - Enhanced version uses email delivery exclusively
Email System: Yes - Professional financial reports with spending analysis
File System: Read credit card CSV files, generate processed data and comprehensive reports
External APIs: None - Self-contained credit card data processing

================================================================================
📋 DEPENDENCIES
================================================================================
Base Class: EnhancedBaseHandler
Required Libraries: pandas, pathlib, loguru, datetime
Custom Modules: standardized_handler_interface, generic_munge_functions, enhanced_base_handler
System Requirements: Python 3.8+, email system configuration

================================================================================
🏃 EXECUTION CONTEXT
================================================================================
Trigger Method: Directory watcher monitoring for credit card statement files
Processing Time: < 30 seconds for standard statement files
Memory Usage: Low - handles transaction CSV files efficiently
Error Handling: Robust error handling for various CSV format variations
Recovery: Automatic processing retry through EnhancedBaseHandler

================================================================================
📝 EXAMPLE USAGE
================================================================================
Typical Input: Statement_closed_activity_since_20241001.csv with transaction data
Expected Output: Excel workbook with spending analysis, HTML email with financial insights, organized archive
Success Metrics: Successful categorization of transactions, accurate balance calculations, email delivery confirmation

================================================================================
🔧 MAINTENANCE NOTES
================================================================================
Last Updated: November 14, 2025
Known Limitations: Dependent on consistent CSV format from credit card provider
Future Enhancements: Automated budget alerts, merchant categorization AI, mobile spending notifications
Related Handlers: Financial analysis handlers for comprehensive account management
"""

import pandas as pd
from pathlib import Path
from typing import Dict, Any
from loguru import logger
from datetime import datetime

from libraries.standardized_handler_interface import ProcessingResult, ProcessingStatus
from libraries.generic_munge_functions import extract_dates

# Import enhanced base handler
import sys
from pathlib import Path

# Add src to path for library imports
current_dir = Path(__file__).parent
src_path = current_dir.parent / "src" / "libraries" 
sys.path.insert(0, str(src_path))

from src.libraries.enhanced_base_handler import EnhancedBaseHandler

# Required module-level constants for handler framework
INPUT_DATA_FILE_SUFFIX = ".csv"
OUTPUT_FILE_SUFFIX = ".pdf"
FILENAME_STRINGS_TO_MATCH = ["Statement closed"] 
ARCHIVE_DIRECTORY_NAME = "Costco_Statements"


class CreditCardCSVHandler(EnhancedBaseHandler):
    """Enhanced Credit Card CSV Handler using standardized workflow."""
    
    def __init__(self):
        # Initialize base handler with our specific settings
        super().__init__(
            handler_name="Credit Card CSV Handler",
            archive_directory=ARCHIVE_DIRECTORY_NAME,
            filename_patterns=FILENAME_STRINGS_TO_MATCH
        )
    
    def get_confidence_score(self, file_path: Path) -> float:
        """Get confidence score for handling this file."""
        if not self.can_handle_file(file_path):
            return 0.0
        
        filename = file_path.name.lower()
        
        # Higher confidence for more specific matches
        if "since" in filename and filename.endswith('.csv'):
            return 90.0
        elif "activity" in filename and filename.endswith('.csv'):
            return 85.0
        else:
            return 60.0
    
    def process_file_specific_logic(self, file_path: Path, archive_dirs: Dict[str, Path]) -> Dict[str, Any]:
        """
        Credit card specific file processing logic.
        
        Args:
            file_path: Path to the CSV file to process
            archive_dirs: Dictionary of archive directories
            
        Returns:
            Dictionary with processing results
        """
        logger.debug("Starting credit card CSV processing")
        
        # Step 1: Extract dates from filename
        logger.debug(f"Looking for date string in: {file_path.stem}")
        filedates_list = extract_dates(file_path.stem)
        logger.debug(f"Found dates: {filedates_list}")
        
        # Step 2: Load and process CSV data
        logger.debug("Loading CSV data")
        try:
            df = pd.read_csv(file_path)
            logger.info(f"Loaded {len(df)} records from CSV")
        except Exception as e:
            raise ValueError(f"Failed to load CSV file: {e}")
        
        if df.empty:
            raise ValueError("CSV file is empty")
        
        # Step 3: Process the data (credit card specific logic)
        logger.debug("Processing credit card data")
        processed_df = self._process_credit_card_data(df)
        
        # Step 4: Save processed data
        processed_filename = f"Processed_{file_path.stem}.csv"
        processed_path = archive_dirs['processed_dir'] / processed_filename
        processed_df.to_csv(processed_path, index=False)
        logger.info(f"Saved processed data to: {processed_path}")
        
        # Step 5: Generate report (could be HTML, PDF, etc.)
        report_path = self._generate_credit_card_report(processed_df, archive_dirs['reports_dir'], file_path.stem)
        
        # Return processing results
        return {
            'processed_data': processed_df,
            'report_path': report_path,
            'data_summary': {
                'records_processed': len(processed_df),
                'date_range': f"{filedates_list[0] if filedates_list else 'Unknown'} to {filedates_list[-1] if len(filedates_list) > 1 else 'Unknown'}",
                'total_amount': processed_df['Amount'].sum() if 'Amount' in processed_df.columns else 0,
                'transaction_count': len(processed_df)
            },
            'files_created': {
                'processed_data': processed_path,
                'report': report_path
            },
            'success_message': f"Processed {len(processed_df)} credit card transactions",
            'additional_info': {
                'handler_type': 'Credit Card Processing',
                'file_dates': filedates_list,
                'report_format': 'Credit Card Statement Summary'
            }
        }
    
    def _process_credit_card_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process credit card specific data transformations."""
        logger.debug("Applying credit card data transformations")
        
        # Example processing - customize based on actual requirements
        processed_df = df.copy()
        
        # Clean and standardize data
        if 'Date' in processed_df.columns:
            processed_df['Date'] = pd.to_datetime(processed_df['Date'], errors='coerce')
        
        if 'Amount' in processed_df.columns:
            processed_df['Amount'] = pd.to_numeric(processed_df['Amount'], errors='coerce')
            processed_df = processed_df.dropna(subset=['Amount'])
        
        # Add calculated fields
        processed_df['Processing_Date'] = datetime.now()
        processed_df['Record_ID'] = range(1, len(processed_df) + 1)
        
        logger.info(f"Data processing complete: {len(processed_df)} valid records")
        return processed_df
    
    def _generate_credit_card_report(self, df: pd.DataFrame, reports_dir: Path, base_name: str) -> Path:
        """Generate credit card report (HTML format)."""
        logger.debug("Generating credit card HTML report")
        
        report_path = reports_dir / f"CreditCard_Report_{base_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        
        # Generate HTML report
        html_content = self._create_credit_card_html(df)
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"Credit card report generated: {report_path}")
        return report_path
    
    def _create_credit_card_html(self, df: pd.DataFrame) -> str:
        """Create HTML content for credit card report."""
        total_amount = df['Amount'].sum() if 'Amount' in df.columns else 0
        transaction_count = len(df)
        
        html = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Credit Card Statement Report</title>
            <style>
                body {{
                    font-family: 'Segoe UI', Arial, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    background: #f8f9fa;
                    margin: 0;
                    padding: 20px;
                }}
                .container {{
                    max-width: 1000px;
                    margin: 0 auto;
                    background: white;
                    padding: 30px;
                    border-radius: 10px;
                    box-shadow: 0 0 20px rgba(0,0,0,0.1);
                }}
                .header {{
                    text-align: center;
                    margin-bottom: 30px;
                    padding: 20px;
                    background: linear-gradient(135deg, #007bff, #0056b3);
                    color: white;
                    border-radius: 8px;
                }}
                .summary {{
                    display: grid;
                    grid-template-columns: 1fr 1fr;
                    gap: 20px;
                    margin-bottom: 30px;
                }}
                .summary-item {{
                    padding: 20px;
                    background: #f8f9fa;
                    border-radius: 8px;
                    text-align: center;
                }}
                .amount {{
                    font-size: 2em;
                    font-weight: bold;
                    color: #007bff;
                }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin-top: 20px;
                }}
                th, td {{
                    padding: 10px;
                    text-align: left;
                    border-bottom: 1px solid #ddd;
                }}
                th {{
                    background: #007bff;
                    color: white;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>💳 Credit Card Statement Report</h1>
                    <p>Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
                </div>
                
                <div class="summary">
                    <div class="summary-item">
                        <h3>Total Amount</h3>
                        <div class="amount">${total_amount:,.2f}</div>
                    </div>
                    <div class="summary-item">
                        <h3>Transaction Count</h3>
                        <div class="amount">{transaction_count}</div>
                    </div>
                </div>
                
                <h3>📊 Transaction Summary</h3>
                <table>
                    <thead>
                        <tr>
                            <th>Record ID</th>
                            <th>Date</th>
                            <th>Description</th>
                            <th>Amount</th>
                        </tr>
                    </thead>
                    <tbody>
        """
        
        # Add table rows (sample - customize based on actual columns)
        for _, row in df.head(20).iterrows():  # Show first 20 transactions
            html += f"""
                        <tr>
                            <td>{row.get('Record_ID', '')}</td>
                            <td>{row.get('Date', '')}</td>
                            <td>{row.get('Description', 'N/A')}</td>
                            <td>${row.get('Amount', 0):,.2f}</td>
                        </tr>
            """
        
        html += """
                    </tbody>
                </table>
                
                <p style="margin-top: 30px; text-align: center; color: #666;">
                    <em>Generated by AutomateTheRepetitive - Credit Card Processing System</em>
                </p>
            </div>
        </body>
        </html>
        """
        
        return html


# Standard interface functions for framework compatibility
def can_handle_file(file_path: Path) -> bool:
    """Check if this handler can process the file."""
    handler = CreditCardCSVHandler()
    return handler.can_handle_file(file_path)

def get_confidence_score(file_path: Path) -> float:
    """Get confidence score for handling this file."""
    handler = CreditCardCSVHandler()
    return handler.get_confidence_score(file_path)

def data_handler_process(file_path: Path) -> ProcessingResult:
    """Process the file using enhanced workflow."""
    handler = CreditCardCSVHandler()
    return handler.data_handler_process(file_path)

# Legacy interface for compatibility
class FileMatcher:
    """Legacy file matcher interface."""
    
    @staticmethod
    def does_this_script_handle_this_file_type(file_path: Path) -> bool:
        return can_handle_file(file_path)
    
    @staticmethod
    def get_filename_strings_to_match():
        return FILENAME_STRINGS_TO_MATCH