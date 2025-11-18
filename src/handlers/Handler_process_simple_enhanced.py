#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Simple Terminal Data Handler - Enhanced Version

================================================================================
📋 HANDLER OVERVIEW
================================================================================
Purpose: Processes terminal transaction CSV files to generate surcharge and settlement reports for business analysis
Version: Enhanced (Email Delivery)
Pattern: EnhancedBaseHandler Implementation
Workflow: 📥 File Detection → 🔄 Data Processing → 🎨 Report Generation → 📧 Email Delivery → 📁 Archive Organization → ✅ Success

================================================================================
📁 INPUT SPECIFICATIONS
================================================================================
File Types: CSV
File Patterns: Files containing terminal transaction data with surcharge and settlement information
Source System: Terminal Management System / POS Data Export
Expected Columns: Terminal ID, Settlement amounts, Surcharge amounts, Withdrawal transactions, Commission data
Data Format: CSV with numeric values for financial calculations

================================================================================
🔄 DATA PROCESSING
================================================================================
Data Transformations:
- Load CSV data into pandas DataFrame
- Validate required columns (Settlement, Surch, WD Trxs, Commission)
- Calculate derived metrics (average surcharge per withdrawal, total commissions)
- Apply data type conversions for financial calculations

Business Logic:
- Sum total surcharge amounts across all terminals
- Calculate total settlement amounts
- Count total withdrawal transactions
- Calculate overall average withdrawal amount (total settlement / total withdrawals)
- Sum total commissions paid

Data Validation:
- Verify presence of required financial columns
- Check for numeric data types in calculation fields
- Handle missing or zero values in division operations

================================================================================
📊 OUTPUT GENERATION
================================================================================
Report Types:
- HTML Report: Professional dashboard with summary statistics and detailed terminal data table
- Excel Report: Formatted spreadsheet with terminal data and professional styling
- Summary Statistics: Total terminals, total surcharge, total settlement, total withdrawals, total commissions, average WD amount

Email Delivery:
- Recipients: Business stakeholders and operations team
- Subject Format: "Simple Terminal Data Report - [Date]"
- Attachments: Excel report with formatted terminal data
- HTML Body: Executive summary with key metrics and data insights

Archive Structure:
- 01_original_data/: Original CSV file preservation
- 02_processed_data/: Processed CSV with calculated fields
- 03_reports/: Generated Excel and HTML reports

================================================================================
🖥️ SYSTEM INTERACTION
================================================================================
Console Output: Yes - Processing logs and status updates via loguru
System Printer: No - Enhanced version uses email delivery only
Email System: Yes - Professional HTML email with Excel attachments
File System: Read CSV files, write processed data and reports to archive structure
External APIs: None - Self-contained processing

================================================================================
📋 DEPENDENCIES
================================================================================
Base Class: EnhancedBaseHandler
Required Libraries: pandas, json, re, pathlib, loguru, datetime
Custom Modules: standardized_handler_interface, generic_excel_functions
System Requirements: Python 3.8+, email configuration

================================================================================
🏃 EXECUTION CONTEXT
================================================================================
Trigger Method: Directory watcher for new CSV files
Processing Time: < 30 seconds for typical terminal data files
Memory Usage: Low - processes standard CSV files efficiently
Error Handling: Comprehensive exception handling with detailed error messages
Recovery: Automatic retry logic through EnhancedBaseHandler framework

================================================================================
📝 EXAMPLE USAGE
================================================================================
Typical Input: terminal_data_20241114.csv with columns for terminal IDs, settlements, surcharges, withdrawals
Expected Output: Excel report with formatted data, HTML dashboard email, archived files in timestamped directory
Success Metrics: Successful email delivery, all files archived, summary statistics calculated accurately

================================================================================
🔧 MAINTENANCE NOTES
================================================================================
Last Updated: November 14, 2025
Known Limitations: Assumes standard CSV format with specific column names
Future Enhancements: Support for multiple CSV formats, real-time dashboard integration
Related Handlers: Handler_PAI_float_report.py (similar terminal data processing)
"""

import pandas as pd
import json
import re
from pathlib import Path
from typing import Dict, Any
from loguru import logger
from datetime import datetime

from libraries.standardized_handler_interface import ProcessingResult, ProcessingStatus
from libraries.generic_excel_functions import apply_excel_formatting_to_dataframe_and_save_spreadsheet

# Import enhanced base handler
import sys
from pathlib import Path

# Add src to path for enhanced base handler import
current_dir = Path(__file__).parent
src_path = current_dir.parent / "src" / "libraries" 
sys.path.insert(0, str(src_path))

from src.libraries.enhanced_base_handler import EnhancedBaseHandler

# Required module-level constants for handler framework
INPUT_DATA_FILE_SUFFIX = ".csv"
OUTPUT_FILE_SUFFIX = ".xlsx"
FILENAME_STRINGS_TO_MATCH = [
    "TerminalTrxData",
    "SimpleTerminalData",
    "terminal_transaction_data",
    "simple_summary"
]
ARCHIVE_DIRECTORY_NAME = "SimpleTerminalData"

# Configuration
FORMATTING_FILE = Path.cwd() / "customization_details" / "ColumnFormatting.json"
REPORT_PERIOD_DAYS = 30


class SimpleTerminalDataHandler(EnhancedBaseHandler):
    """Enhanced Simple Terminal Data Handler with email delivery instead of printing."""
    
    def __init__(self):
        # Initialize base handler with our specific settings
        super().__init__(
            handler_name="Simple Terminal Data Handler",
            archive_directory=ARCHIVE_DIRECTORY_NAME,
            filename_patterns=FILENAME_STRINGS_TO_MATCH
        )
    
    def get_confidence_score(self, file_path: Path) -> float:
        """Get confidence score for handling this file."""
        if not self.can_handle_file(file_path):
            return 0.0
        
        filename = file_path.name.lower()
        
        # Higher confidence for more specific matches
        if "terminaltrxdata" in filename:
            return 95.0
        elif "simple" in filename and "terminal" in filename:
            return 90.0
        elif any(pattern.lower() in filename for pattern in FILENAME_STRINGS_TO_MATCH):
            return 85.0
        else:
            return 75.0
    
    def process_file_specific_logic(self, file_path: Path, archive_dirs: Dict[str, Path]) -> Dict[str, Any]:
        """
        Simple Terminal Data specific file processing logic.
        
        Args:
            file_path: Path to the CSV file to process
            archive_dirs: Dictionary of archive directories
            
        Returns:
            Dictionary with processing results
        """
        logger.debug("Starting Simple Terminal Data processing")
        
        # Step 1: Process the CSV data
        logger.debug("Processing simple terminal data CSV")
        try:
            processed_df = self._process_simple_summary_csv(file_path)
            logger.info(f"CSV processing completed successfully, {len(processed_df)} records found")
        except Exception as e:
            raise ValueError(f"CSV processing failed: {e}")
        
        if len(processed_df) < 1:
            raise ValueError("No data found in processed file")
        
        # Step 2: Save processed data
        processed_data_path = archive_dirs['processed_dir'] / f"Processed_{file_path.stem}.csv"
        processed_df.to_csv(processed_data_path, index=False)
        logger.info(f"Saved processed data to: {processed_data_path}")
        
        # Step 3: Generate Excel report with professional formatting
        report_date = datetime.now().strftime("%Y%m%d")
        excel_report_path = archive_dirs['reports_dir'] / f"SimpleTerminalReport_{report_date}.xlsx"
        logger.debug("Applying Excel formatting and saving report")
        apply_excel_formatting_to_dataframe_and_save_spreadsheet(excel_report_path, processed_df)
        logger.info(f"Simple terminal report generated: {excel_report_path}")
        
        # Step 4: Generate HTML summary report for email
        html_report_path = self._generate_html_report(processed_df, report_date, archive_dirs['reports_dir'])
        
        # Calculate summary statistics
        total_surcharge = processed_df['Surch'].sum() if 'Surch' in processed_df.columns else 0
        total_settlement = processed_df['Settlement'].sum() if 'Settlement' in processed_df.columns else 0
        total_withdrawals = processed_df['WD Trxs'].sum() if 'WD Trxs' in processed_df.columns else 0
        avg_surcharge_per_wd = total_surcharge / total_withdrawals if total_withdrawals > 0 else 0
        
        return {
            'processed_data': processed_df,
            'report_path': html_report_path,
            'excel_path': excel_report_path,
            'data_summary': {
                'records_processed': len(processed_df),
                'report_date': report_date,
                'total_surcharge': float(total_surcharge),
                'total_settlement': float(total_settlement),
                'total_withdrawals': int(total_withdrawals),
                'avg_surcharge_per_wd': float(avg_surcharge_per_wd)
            },
            'files_created': {
                'processed_csv': processed_data_path,
                'excel_report': excel_report_path,
                'html_report': html_report_path
            },
            'success_message': f"Simple terminal data for {report_date} processed and ready for email delivery"
        }
    
    def _process_simple_summary_csv(self, file_path: Path) -> pd.DataFrame:
        """
        Process the simple summary CSV file and apply necessary transformations.
        
        Args:
            file_path: Path to the CSV file
            
        Returns:
            Processed DataFrame with calculated columns
        """
        logger.debug(f"Reading CSV file: {file_path}")
        
        # Load input CSV into DataFrame
        try:
            df = pd.read_csv(file_path)
            logger.debug(f"Read CSV file {file_path} with {len(df)} rows and {len(df.columns)} columns.")
        except Exception as e:
            logger.error(f"Problem using pandas to read {file_path}: {e}")
            raise
        
        # Load formatting configuration if available
        column_details = self._load_formatting_config()
        
        # Clean and convert numeric columns
        df = self._clean_numeric_columns(df)
        
        # Calculate derived columns
        df = self._calculate_derived_columns(df)
        
        # Extract commission information
        df = self._extract_commission_data(df)
        
        # Clean up DataFrame for final output
        df = self._cleanup_dataframe(df)
        
        # Sort by surcharge amount (highest first)
        df = df.sort_values("Surch", ascending=False)
        logger.debug("Sorted dataframe by 'Surch' in descending order.")
        
        return df
    
    def _load_formatting_config(self) -> Dict:
        """Load column formatting configuration from JSON file."""
        logger.debug(f"Attempting to read formatting file at {FORMATTING_FILE}")
        try:
            with open(FORMATTING_FILE) as json_data:
                column_details = json.load(json_data)
            logger.info(f"Loaded column formatting from {FORMATTING_FILE}")
            return column_details
        except FileNotFoundError:
            logger.warning(f"Formatting file not found: {FORMATTING_FILE}. Proceeding without it.")
            return {}
        except Exception as e:
            logger.error(f"Error reading formatting file: {e}. Proceeding without formatting.")
            return {}
    
    def _clean_numeric_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and convert numeric string columns to proper numeric types."""
        logger.debug("Cleaning numeric columns")
        
        # Clean and convert "Surch" column
        try:
            cleaned_surch = df["Surch"].replace(r"[\$,)]", "", regex=True)
            df["Surch"] = cleaned_surch.astype(float)
            logger.debug("Cleaned 'Surch' column")
        except KeyError as e:
            logger.error(f"KeyError in dataframe during Surch cleanup: {e}")
            raise
        
        # Clean and convert "Settlement" column
        try:
            cleaned_settlement = df["Settlement"].replace(r"[\$,)]", "", regex=True)
            df["Settlement"] = cleaned_settlement.astype(float)
            logger.debug("Cleaned 'Settlement' column")
        except KeyError as e:
            logger.error(f"KeyError in dataframe during Settlement cleanup: {e}")
            raise
        
        # Convert "WD Trxs" to float
        try:
            df["WD Trxs"] = df["WD Trxs"].astype(float)
            logger.debug("Converted 'WD Trxs' to numeric")
        except KeyError as e:
            logger.error(f"KeyError in dataframe converting WD Trxs: {e}")
            raise
        
        return df
    
    def _calculate_derived_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate derived columns for analysis."""
        logger.debug("Calculating derived columns")
        
        # Calculate surcharge per withdrawal
        def calc_surcharge_per_wd(row):
            """Calculate the surcharge earned per withdrawal."""
            wd = row["WD Trxs"]
            return round(row["Surch"] / wd, 2) if wd > 0 else 0
        
        try:
            df["Surcharge amt"] = df.apply(calc_surcharge_per_wd, axis=1)
            logger.debug("Calculated 'Surcharge amt' column")
        except KeyError as e:
            logger.error(f"KeyError during Surcharge amt calculation: {e}")
            raise
        
        # Calculate average withdrawal amount
        def calc_avg_wd(row):
            """Calculate the average amount of withdrawals."""
            wd = row["WD Trxs"]
            return round(row["Settlement"] / wd, 2) if wd > 0 else 0
        
        try:
            df["Average WD amount"] = df.apply(calc_avg_wd, axis=1)
            logger.debug("Calculated 'Average WD amount' column")
        except KeyError as e:
            logger.error(f"KeyError during Average WD amount calculation: {e}")
            raise
        
        # Calculate daily average vault amount
        def calc_daily_avg(row):
            """Calculate daily withdrawal average over report period."""
            return round(row["Settlement"] / REPORT_PERIOD_DAYS, 2)
        
        try:
            df["Daily Vault AVG"] = df.apply(calc_daily_avg, axis=1)
            logger.debug(f"Calculated 'Daily Vault AVG' over {REPORT_PERIOD_DAYS} days")
        except KeyError as e:
            logger.error(f"KeyError during Daily Vault AVG calculation: {e}")
            raise
        
        return df
    
    def _extract_commission_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extract commission rate from Group column and calculate total commission."""
        logger.debug("Extracting commission data")
        
        try:
            def extract_commission_rate(val):
                """Extract commission rate from string value."""
                if isinstance(val, str) and "Commission" in val:
                    match = re.search(r"([-]?\d+(?:\.\d+)?)", val)
                    return float(match.group(1)) if match else 0.0
                return 0.0
            
            df["Commission"] = df["Group"].apply(extract_commission_rate)
            logger.debug("Extracted commission rate into 'Commission' column.")
        except KeyError:
            logger.warning("'Group' column not found; 'Commission' column initialized to 0.")
            df["Commission"] = 0.0
        
        # Calculate total commission if 'Surcharge WDs' column exists
        try:
            if 'Surcharge WDs' in df.columns:
                df["Commission"] = df["Commission"] * df["Surcharge WDs"]
                logger.debug("Computed total Commission as commission rate * 'Surcharge WDs'.")
        except KeyError as e:
            logger.warning(f"Could not compute total commission: {e}")
        
        return df
    
    def _cleanup_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove unnecessary columns from the output DataFrame."""
        logger.debug("Cleaning up dataframe for output")
        
        # Define columns to remove (if they exist)
        columns_to_drop = ["Settlement Date", "Terminal", "Group"]
        existing_columns_to_drop = [col for col in columns_to_drop if col in df.columns]
        
        if existing_columns_to_drop:
            df = df.drop(existing_columns_to_drop, axis=1)
            logger.debug(f"Dropped columns: {existing_columns_to_drop}")
        
        return df
    
    def _generate_html_report(self, df: pd.DataFrame, report_date: str, reports_dir: Path) -> Path:
        """Generate HTML summary report for email delivery."""
        html_file_path = reports_dir / f"SimpleTerminalReport_{report_date}.html"
        
        # Calculate summary statistics
        total_surcharge = df['Surch'].sum() if 'Surch' in df.columns else 0
        total_settlement = df['Settlement'].sum() if 'Settlement' in df.columns else 0
        total_withdrawals = df['WD Trxs'].sum() if 'WD Trxs' in df.columns else 0
        total_commissions = df['Commission'].sum() if 'Commission' in df.columns else 0
        overall_avg_wd = total_settlement / total_withdrawals if total_withdrawals > 0 else 0
        terminal_count = len(df)
        
        # Generate HTML content
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Simple Terminal Data Report - {report_date}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .header {{ background-color: #2c3e50; color: white; padding: 20px; text-align: center; }}
                .summary {{ background-color: #ecf0f1; padding: 20px; margin: 20px 0; }}
                .metric {{ display: inline-block; margin: 10px 20px; text-align: center; }}
                .metric-value {{ font-size: 2em; font-weight: bold; color: #27ae60; }}
                .metric-label {{ font-size: 0.9em; color: #7f8c8d; }}
                table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: right; }}
                th {{ background-color: #34495e; color: white; }}
                .currency {{ color: #27ae60; font-weight: bold; }}
                .footer {{ margin-top: 30px; font-size: 0.9em; color: #7f8c8d; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Simple Terminal Data Report</h1>
                <p>Report Date: {report_date}</p>
            </div>
            
            <div class="summary">
                <h2>Summary Statistics</h2>
                <div class="metric">
                    <div class="metric-value">{terminal_count}</div>
                    <div class="metric-label">Total Terminals</div>
                </div>
                <div class="metric">
                    <div class="metric-value currency">${total_surcharge:,.2f}</div>
                    <div class="metric-label">Total Surcharge</div>
                </div>
                <div class="metric">
                    <div class="metric-value currency">${total_settlement:,.2f}</div>
                    <div class="metric-label">Total Settlement</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{total_withdrawals:,.0f}</div>
                    <div class="metric-label">Total Withdrawals</div>
                </div>
                <div class="metric">
                    <div class="metric-value currency">${total_commissions:,.2f}</div>
                    <div class="metric-label">Total Commissions Paid</div>
                </div>
                <div class="metric">
                    <div class="metric-value currency">${overall_avg_wd:,.2f}</div>
                    <div class="metric-label">Overall Average WD Amount</div>
                </div>
            </div>
            
            <h2>Terminal Details</h2>
            {df.to_html(classes='data-table', table_id='terminal-data', escape=False)}
            
            <div class="footer">
                <p>Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} by Enhanced Simple Terminal Data Handler</p>
                <p>Report covers {REPORT_PERIOD_DAYS}-day period</p>
            </div>
        </body>
        </html>
        """
        
        # Write HTML file
        with open(html_file_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"HTML report generated: {html_file_path}")
        return html_file_path


# Legacy compatibility - maintain the old interface for backward compatibility
declaration = SimpleTerminalDataHandler()


def data_handler_process(file_path: Path) -> ProcessingResult:
    """
    Legacy function for backward compatibility.
    Routes to the enhanced handler's complete workflow.
    """
    handler = SimpleTerminalDataHandler()
    return handler.data_handler_process(file_path)


# For testing purposes - maintain access to the core processing function
def process_simple_summary_csv(file_path: Path):
    """Legacy function wrapper for testing purposes."""
    handler = SimpleTerminalDataHandler()
    return handler._process_simple_summary_csv(file_path)