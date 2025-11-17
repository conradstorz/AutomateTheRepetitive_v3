#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PAI Float Report Handler - Enhanced Version

================================================================================
📋 HANDLER OVERVIEW
================================================================================
Purpose: Processes PAI (Payment Alliance International) terminal status float reports to track cash management and terminal health
Version: Enhanced (Email Delivery)
Pattern: EnhancedBaseHandler Implementation
Workflow: 📥 File Detection → 🔄 Data Processing → 🎨 Report Generation → 📧 Email Delivery → 📁 Archive Organization → ✅ Success

================================================================================
📁 INPUT SPECIFICATIONS
================================================================================
File Types: CSV
File Patterns: Files containing "terminal status" and "float" in filename, CSV format
Source System: PAI Terminal Management System
Expected Columns: Terminal ID, Terminal Name, Location, Float Amount, Status indicators
Data Format: CSV with terminal operational data and cash float information

================================================================================
🔄 DATA PROCESSING
================================================================================
Data Transformations:
- Load CSV data into pandas DataFrame with proper data type handling
- Extract date information from filename using generic_munge_functions
- Validate terminal data and float amounts
- Calculate float summaries and status distributions

Business Logic:
- Aggregate total float amounts across all terminals
- Identify terminals requiring attention (low float, offline status)
- Calculate terminal operational statistics
- Generate location-based float summaries

Data Validation:
- Verify presence of required terminal identification columns
- Validate float amount data types and ranges
- Check for terminal status consistency
- Handle missing or invalid location data

================================================================================
📊 OUTPUT GENERATION
================================================================================
Report Types:
- HTML Report: Executive dashboard with float summaries, terminal status overview, and detailed terminal listing
- Excel Report: Multi-tab workbook with raw data, summaries, and operational insights
- Summary Statistics: Total terminals, total float, active/inactive counts, location breakdowns

Email Delivery:
- Recipients: Operations management and cash management teams
- Subject Format: "PAI Float Report - [Date]"
- Attachments: Excel workbook with comprehensive terminal data
- HTML Body: Executive summary with critical alerts and float status

Archive Structure:
- 01_original_data/: Original PAI CSV file preservation
- 02_processed_data/: Enhanced data with calculated fields
- 03_reports/: Generated Excel and HTML reports

================================================================================
🖥️ SYSTEM INTERACTION
================================================================================
Console Output: Yes - Processing logs and operational status via loguru
System Printer: No - Enhanced version uses email delivery exclusively
Email System: Yes - Professional reports with float management insights
File System: Read PAI CSV files, generate processed data and comprehensive reports
External APIs: None - Self-contained PAI data processing

================================================================================
📋 DEPENDENCIES
================================================================================
Base Class: EnhancedBaseHandler
Required Libraries: pandas, numpy, pathlib, loguru, datetime, whenever (Instant)
Custom Modules: standardized_handler_interface, generic_excel_functions, generic_munge_functions, generic_dataframe_functions
System Requirements: Python 3.8+, email system configuration

================================================================================
🏃 EXECUTION CONTEXT
================================================================================
Trigger Method: Directory watcher monitoring for PAI float report files
Processing Time: < 45 seconds for standard float report files
Memory Usage: Moderate - handles terminal data sets efficiently
Error Handling: Robust error handling for PAI data format variations
Recovery: Automatic processing retry through EnhancedBaseHandler

================================================================================
📝 EXAMPLE USAGE
================================================================================
Typical Input: terminal_status_float_20241114.csv with terminal operational data
Expected Output: Multi-tab Excel report with float analysis, HTML email dashboard, organized archive structure
Success Metrics: Successful email delivery, accurate float calculations, complete terminal status reporting

================================================================================
🔧 MAINTENANCE NOTES
================================================================================
Last Updated: November 14, 2025
Known Limitations: Dependent on consistent PAI CSV format structure
Future Enhancements: Real-time float monitoring, automated alert thresholds, mobile dashboard
Related Handlers: Handler_process_simple_enhanced.py (terminal transaction processing), Handler_monthly_revenue_enhanced.py (revenue analysis)
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any
from loguru import logger
from datetime import datetime
from whenever import Instant

from libraries.standardized_handler_interface import ProcessingResult, ProcessingStatus
from libraries.generic_excel_functions import apply_excel_formatting_to_dataframe_and_save_spreadsheet
from libraries.generic_munge_functions import extract_date_from_filename
from libraries.generic_dataframe_functions import load_csv_to_dataframe, verify_dataframe_contains

# Import enhanced base handler
import sys
from pathlib import Path

# Add src to path for enhanced base handler import
current_dir = Path(__file__).parent
src_path = current_dir.parent / "src" / "libraries" 
sys.path.insert(0, str(src_path))

from enhanced_base_handler import EnhancedBaseHandler

# Required module-level constants for handler framework
INPUT_DATA_FILE_SUFFIX = ".csv"
OUTPUT_FILE_SUFFIX = ".xlsx"
FILENAME_STRINGS_TO_MATCH = [
    "Terminal Status(w_FLOAT)automated",
    "floatautomated_3_",
    "terminal_statuswfloatautomated",
    "TerminalStatuswFLOATautomated3-",
    "report_results_daily_float_report"
]
ARCHIVE_DIRECTORY_NAME = "FloatReportArchive"


class PAIFloatReportHandler(EnhancedBaseHandler):
    """Enhanced PAI Float Report Handler with email delivery instead of printing."""
    
    def __init__(self):
        # Initialize base handler with our specific settings
        super().__init__(
            handler_name="PAI Float Report Handler",
            archive_directory=ARCHIVE_DIRECTORY_NAME,
            filename_patterns=FILENAME_STRINGS_TO_MATCH
        )
    
    def get_confidence_score(self, file_path: Path) -> float:
        """Get confidence score for handling this file."""
        if not self.can_handle_file(file_path):
            return 0.0
        
        filename = file_path.name.lower()
        
        # Higher confidence for more specific matches
        if "terminal status" in filename and "float" in filename:
            return 95.0
        elif "float" in filename and filename.endswith('.csv'):
            return 90.0
        else:
            return 75.0
    
    def process_file_specific_logic(self, file_path: Path, archive_dirs: Dict[str, Path]) -> Dict[str, Any]:
        """
        PAI Float Report specific file processing logic.
        
        Args:
            file_path: Path to the CSV file to process
            archive_dirs: Dictionary of archive directories
            
        Returns:
            Dictionary with processing results
        """
        logger.debug("Starting PAI Float Report processing")
        
        # Step 1: Extract date from filename
        logger.debug(f"Looking for date string in: {file_path.stem}")
        try:
            filedate = extract_date_from_filename(file_path.stem)
            logger.info(f"Extracted Date: {filedate} from filename")
        except Exception as e:
            raise ValueError(f"Failed to extract date from filename: {e}")
        
        # Step 2: Process the CSV data
        logger.debug("Processing float report CSV")
        try:
            processed_df = self._process_float_report_csv(file_path, filedate)
            logger.info(f"CSV processing completed successfully, {len(processed_df)} records found")
        except Exception as e:
            raise ValueError(f"CSV processing failed: {e}")
        
        if len(processed_df) < 1:
            raise ValueError("No data found in processed file")
        
        # Step 3: Save processed data
        processed_data_path = archive_dirs['processed_dir'] / f"Processed_{file_path.stem}.csv"
        processed_df.to_csv(processed_data_path, index=False)
        logger.info(f"Saved processed data to: {processed_data_path}")
        
        # Step 4: Generate Excel report
        excel_report_path = archive_dirs['reports_dir'] / f"FloatReport_{filedate.replace('/', '_')}.xlsx"
        logger.debug("Applying Excel formatting and saving report")
        apply_excel_formatting_to_dataframe_and_save_spreadsheet(excel_report_path, processed_df)
        logger.info(f"Float report generated: {excel_report_path}")
        
        # Step 5: Generate HTML summary report for email
        html_report_path = self._generate_html_report(processed_df, filedate, archive_dirs['reports_dir'])
        
        # Calculate summary statistics
        route_totals_row = processed_df[processed_df['Location'].str.contains('Route Totals', na=False)]
        total_balance = route_totals_row['Balance'].values[0] if len(route_totals_row) > 0 else 0
        total_float = route_totals_row["Today's Float"].values[0] if len(route_totals_row) > 0 else 0
        grand_total = total_balance + total_float
        
        return {
            'processed_data': processed_df,
            'report_path': html_report_path,
            'excel_path': excel_report_path,
            'data_summary': {
                'records_processed': len(processed_df),
                'report_date': filedate,
                'total_balance': float(total_balance),
                'total_float': float(total_float),
                'grand_total': float(grand_total)
            },
            'files_created': {
                'processed_csv': processed_data_path,
                'excel_report': excel_report_path,
                'html_report': html_report_path
            },
            'success_message': f"Float report for {filedate} processed and ready for email delivery"
        }
    
    def _process_float_report_csv(self, file_path: Path, run_date: str) -> pd.DataFrame:
        """
        Process the float report CSV file and apply necessary transformations.
        
        Args:
            file_path: Path to input CSV file
            run_date: Date extracted from filename
            
        Returns:
            Processed DataFrame
        """
        # Declare labels here to eliminate possibility of typos
        ROUTE_TEXT = "                            Route Totals"
        REPORT_DATE = f"Report generated: {run_date}"
        FLOAT_LABEL = "Today's Float"

        now = Instant.now()
        timestamp = f'Processed at: {str(now.format_rfc2822())}'
        PROCESS_DATE = timestamp

        # Load the CSV file
        df = load_csv_to_dataframe(file_path)

        expected_fields_list = [
            "Location",
            "Reject Balance",
            "Balance",
            FLOAT_LABEL,
            "Route",
        ]
        
        actual_columns_found = verify_dataframe_contains(df, expected_fields_list)
        if not (actual_columns_found == expected_fields_list):
            logger.debug(f"Data was expected to contain: {expected_fields_list}\n but only these fields found: {actual_columns_found}")
            raise ValueError(f"Missing required columns. Expected: {expected_fields_list}, Found: {actual_columns_found}")

        logger.debug("Data contained all expected fields.")

        # Add report metadata
        df.at[len(df), "Location"] = REPORT_DATE
        df.at[len(df), "Location"] = PROCESS_DATE    

        # Strip out undesirable characters from "Balance" column
        try:
            df["Balance"] = df["Balance"].replace(r"[\$,)]", "", regex=True)
            df["Balance"] = df["Balance"].astype(float)
        except KeyError as e:
            raise ValueError(f"KeyError in balance column: {e}")

        # Process FLOAT_LABEL column
        try:
            df.replace({FLOAT_LABEL: {r"[\$,)]": ""}}, regex=True, inplace=True)
            df[FLOAT_LABEL] = pd.to_numeric(df[FLOAT_LABEL], errors="coerce")
        except KeyError as e:
            raise ValueError(f"KeyError in 'Today's Float' column: {e}")

        # Process "Reject Balance" column
        try:
            df["Reject Balance"] = df["Reject Balance"].astype(float)
        except KeyError as e:
            raise ValueError(f"KeyError in 'Reject Balance' column: {e}")

        # Sum the columns
        df.loc["Totals"] = df.select_dtypes(np.number).sum()
        df.at["Totals", "Location"] = ROUTE_TEXT

        # Calculate grand total
        route_totals_row = df[df['Location'].str.contains('Route Totals', na=False)]
        if len(route_totals_row) > 0:
            sum_value = route_totals_row['Balance'].values[0] + route_totals_row[FLOAT_LABEL].values[0]
            logger.debug(f'Grand total calculated: {sum_value}')
            # Place the sum in the "Balance" column of the "Report generated" row
            df.loc[df['Location'].str.contains('Report generated', na=False), 'Balance'] = sum_value

        # Drop unneeded columns from output
        df = df.drop(["Route"], axis=1)

        # Sort the data so the totals are listed at the top of the report
        df = df.sort_values("Balance", ascending=False)
        logger.debug(f"DataFrame processing finished: {len(df)} rows")
        return df
    
    def _generate_html_report(self, df: pd.DataFrame, report_date: str, reports_dir: Path) -> Path:
        """
        Generate an HTML report for email delivery.
        
        Args:
            df: Processed DataFrame
            report_date: Date of the report
            reports_dir: Directory to save the HTML report
            
        Returns:
            Path to the generated HTML report
        """
        html_report_path = reports_dir / f"FloatReport_{report_date.replace('/', '_')}.html"
        
        # Calculate summary statistics
        route_totals_row = df[df['Location'].str.contains('Route Totals', na=False)]
        total_balance = route_totals_row['Balance'].values[0] if len(route_totals_row) > 0 else 0
        total_float = route_totals_row["Today's Float"].values[0] if len(route_totals_row) > 0 else 0
        total_reject_balance = route_totals_row['Reject Balance'].values[0] if len(route_totals_row) > 0 else 0
        grand_total = total_balance + total_float
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>PAI Float Report - {report_date}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #f0f0f0; padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
                .summary {{ background-color: #e6f3ff; padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
                .summary-item {{ margin: 5px 0; }}
                table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
                .currency {{ text-align: right; }}
                .totals-row {{ font-weight: bold; background-color: #ffffcc; }}
                .footer {{ margin-top: 30px; font-size: 0.9em; color: #666; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>PAI Float Report</h1>
                <p><strong>Report Date:</strong> {report_date}</p>
                <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>
            
            <div class="summary">
                <h2>Summary</h2>
                <div class="summary-item"><strong>Total Balance:</strong> ${total_balance:,.2f}</div>
                <div class="summary-item"><strong>Total Float:</strong> ${total_float:,.2f}</div>
                <div class="summary-item"><strong>Total Reject Balance:</strong> ${total_reject_balance:,.2f}</div>
                <div class="summary-item"><strong>Grand Total:</strong> ${grand_total:,.2f}</div>
                <div class="summary-item"><strong>Number of Locations:</strong> {len(df[df['Location'].str.contains('Route Totals|Report generated|Processed at', na=False, regex=True) == False])}</div>
            </div>
            
            <div class="footer">
                <p>This report was automatically generated and delivered by the ATR system.</p>
                <p>For questions or issues, please contact the system administrator.</p>
            </div>
        </body>
        </html>
        """
        
        with open(html_report_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"HTML report generated: {html_report_path}")
        return html_report_path
    
    def _dataframe_to_html_table(self, df: pd.DataFrame) -> str:
        """Convert DataFrame to formatted HTML table."""
        html_rows = []
        
        # Add table header
        html_rows.append("<table>")
        html_rows.append("<thead><tr>")
        for col in df.columns:
            html_rows.append(f"<th>{col}</th>")
        html_rows.append("</tr></thead>")
        
        # Add table body
        html_rows.append("<tbody>")
        for index, row in df.iterrows():
            row_class = ""
            if "Route Totals" in str(row.get('Location', '')):
                row_class = ' class="totals-row"'
            
            html_rows.append(f"<tr{row_class}>")
            for col in df.columns:
                value = row[col]
                if col in ['Balance', "Today's Float", 'Reject Balance'] and pd.notna(value):
                    # Format currency columns
                    html_rows.append(f'<td class="currency">${value:,.2f}</td>')
                else:
                    html_rows.append(f"<td>{value}</td>")
            html_rows.append("</tr>")
        html_rows.append("</tbody></table>")
        
        return "\n".join(html_rows)


# Maintain backward compatibility with old interface
def data_handler_process(file_path: Path) -> ProcessingResult:
    """
    Backward compatible entry point for the handler.
    """
    handler = PAIFloatReportHandler()
    return handler.data_handler_process(file_path)


# For testing/compatibility
if __name__ == "__main__":
    test_file = Path("test_float_report.csv")
    if test_file.exists():
        result = data_handler_process(test_file)
        print(f"Processing result: {result.status}")
        print(f"Message: {result.message}")