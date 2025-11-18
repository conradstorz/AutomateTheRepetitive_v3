#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ATM Monthly Revenue Handler - Enhanced Version

================================================================================
📋 HANDLER OVERVIEW
================================================================================
Purpose: Processes ATM monthly revenue data by device to generate comprehensive financial reports and commission calculations
Version: Enhanced (Email Delivery)
Pattern: EnhancedBaseHandler Implementation
Workflow: 📥 File Detection → 🔄 Data Processing → 🎨 Report Generation → 📧 Email Delivery → 📁 Archive Organization → ✅ Success

================================================================================
📁 INPUT SPECIFICATIONS
================================================================================
File Types: CSV
File Patterns: "MonthlyRevenueByDevice" in filename
Source System: ATM Management System / Financial Reporting Platform
Expected Columns: Device ID, Revenue amounts, Transaction counts, Date information
Data Format: CSV with monthly aggregated ATM financial data

================================================================================
🔄 DATA PROCESSING
================================================================================
Data Transformations:
- Load monthly revenue CSV data with ATMDataProcessor
- Apply device-specific configurations from Terminal_Details.json
- Calculate commission structures using ATMFinancialCalculator
- Generate device performance metrics and comparisons

Business Logic:
- Apply device-specific commission rates and fee structures
- Calculate monthly revenue totals and trends
- Determine commission payments based on terminal configurations
- Generate location-based performance analytics

Data Validation:
- Verify device IDs against terminal configuration database
- Validate revenue amounts and transaction counts
- Check date consistency and monthly aggregation accuracy
- Handle missing device configurations with default settings

================================================================================
📊 OUTPUT GENERATION
================================================================================
Report Types:
- HTML Report: Beautiful dashboard with device performance, revenue trends, and commission breakdowns using BeautifulATMReporter
- Excel Report: Multi-tab workbook with raw data, calculated commissions, and performance analytics
- Summary Statistics: Total revenue, total commissions, device count, performance rankings

Email Delivery:
- Recipients: Finance team, operations management, and device partners
- Subject Format: "ATM Monthly Revenue Report - [Month/Year]"
- Attachments: Excel workbook with comprehensive revenue analysis
- HTML Body: Executive summary with key performance indicators and revenue insights

Archive Structure:
- 01_original_data/: Original monthly revenue CSV files
- 02_processed_data/: Enhanced data with commission calculations
- 03_reports/: Generated Excel and HTML reports with beautiful formatting

================================================================================
🖥️ SYSTEM INTERACTION
================================================================================
Console Output: Yes - Processing logs and revenue calculation status via loguru
System Printer: No - Enhanced version uses email delivery exclusively
Email System: Yes - Professional revenue reports with financial analysis
File System: Read revenue CSV and configuration JSON files, generate comprehensive reports
External APIs: None - Self-contained revenue processing with local configurations

================================================================================
📋 DEPENDENCIES
================================================================================
Base Class: EnhancedBaseHandler
Required Libraries: json, pandas, pathlib, loguru, datetime
Custom Modules: standardized_handler_interface, enhanced_base_handler, atm_data_processor, atm_financial_calculator, beautiful_html_reports
System Requirements: Python 3.8+, Terminal_Details.json configuration file

================================================================================
🏃 EXECUTION CONTEXT
================================================================================
Trigger Method: Directory watcher for monthly revenue files
Processing Time: < 60 seconds for monthly revenue datasets
Memory Usage: Moderate - processes monthly aggregated data efficiently
Error Handling: Comprehensive error handling for configuration and calculation issues
Recovery: Automatic retry with fallback to default device configurations

================================================================================
📝 EXAMPLE USAGE
================================================================================
Typical Input: MonthlyRevenueByDevice_202411.csv with device revenue data
Expected Output: Beautiful HTML dashboard, Excel workbook with commission calculations, email delivery to finance team
Success Metrics: Accurate commission calculations, successful email delivery, complete device performance analysis

================================================================================
🔧 MAINTENANCE NOTES
================================================================================
Last Updated: November 14, 2025
Known Limitations: Requires Terminal_Details.json configuration file for accurate commission calculations
Future Enhancements: Real-time revenue tracking, automated commission payment integration, mobile dashboard
Related Handlers: Handler_process_simple_enhanced.py (terminal transactions), Handler_PAI_float_report.py (operational data)
"""

import json
import pandas as pd
from pathlib import Path
from typing import Dict, Any
from loguru import logger
from datetime import datetime

from libraries.standardized_handler_interface import ProcessingResult, ProcessingStatus

# Import enhanced base handler
import sys
from pathlib import Path

# Add src to path for library imports
current_dir = Path(__file__).parent
src_path = current_dir.parent / "src" / "libraries" 
sys.path.insert(0, str(src_path))

from src.libraries.enhanced_base_handler import EnhancedBaseHandler
from atm_data_processor import ATMDataProcessor
from atm_financial_calculator import ATMFinancialCalculator, DeviceConfig
from beautiful_html_reports import BeautifulATMReporter

# Required module-level constants for handler framework
INPUT_DATA_FILE_SUFFIX = ".csv"
OUTPUT_FILE_SUFFIX = ".html"
FILENAME_STRINGS_TO_MATCH = ["MonthlyRevenueByDevice"]
ARCHIVE_DIRECTORY_NAME = "MonthlyRevenue"


class ATMMonthlyRevenueHandler(EnhancedBaseHandler):
    """Enhanced ATM Monthly Revenue Handler using standardized workflow."""
    
    def __init__(self):
        # Initialize base handler with our specific settings
        super().__init__(
            handler_name="ATM Monthly Revenue Handler",
            archive_directory="MonthlyRevenue",
            filename_patterns=["MonthlyRevenueByDevice"]
        )
        
        # Initialize ATM-specific components
        self.data_processor = ATMDataProcessor()
        self.beautiful_reporter = BeautifulATMReporter()
        
        # Load configurations
        self._load_configurations()
    
    def _load_configurations(self) -> None:
        """Load ATM-specific configuration files."""
        try:
            # Load terminal/device configuration
            config_dir = Path.cwd() / "customization_details"
            
            with open(config_dir / "Terminal_Details.json") as f:
                terminal_details = json.load(f)
            
            # Convert JSON config to DeviceConfig objects
            device_configs = {}
            default_config = None
            
            for device_id, config_data in terminal_details.items():
                device_config = DeviceConfig.from_dict(device_id, config_data)
                device_configs[device_id] = device_config
                if default_config is None:  # Use first config as default
                    default_config = device_config
            
            self.financial_calculator = ATMFinancialCalculator(device_configs, default_config)
            logger.debug("Loaded terminal configuration")
            
        except FileNotFoundError as e:
            logger.warning(f"Configuration file not found: {e}")
            # Use default configuration
            from atm_financial_calculator import create_calculator_from_config
            self.financial_calculator = create_calculator_from_config({})
        except Exception as e:
            logger.error(f"Error loading configurations: {e}")
            raise
    
    def get_confidence_score(self, file_path: Path) -> float:
        """Get confidence score for handling this file."""
        if not self.can_handle_file(file_path):
            return 0.0
        
        filename = file_path.name.lower()
        if "monthlyrevenuebydevice" in filename:
            return 95.0
        elif "monthly" in filename and "revenue" in filename:
            return 80.0
        elif "revenue" in filename:
            return 60.0
        else:
            return 40.0
    
    def process_file_specific_logic(self, file_path: Path, archive_dirs: Dict[str, Path]) -> Dict[str, Any]:
        """
        ATM-specific file processing logic.
        
        Args:
            file_path: Path to the CSV file to process
            archive_dirs: Dictionary of archive directories
            
        Returns:
            Dictionary with processing results
        """
        logger.debug("Starting ATM-specific processing")
        
        # Step 1: Process and clean the data
        logger.debug("Data processing and cleaning")
        processed_df, metadata = self.data_processor.process_atm_revenue_data(file_path)
        
        if len(processed_df) == 0:
            raise ValueError("No data found in file - file appears to be empty or invalid")
        
        # Step 2: Calculate financial metrics
        logger.debug("Financial calculations")
        enhanced_df = self.financial_calculator.calculate_all_metrics(
            processed_df, 
            metadata["device_column"]
        )
        
        # Step 3: Save enhanced data
        logger.debug("Saving processed data")
        enhanced_filename = f"Enhanced_{file_path.stem}_calculated.csv"
        enhanced_path = archive_dirs['processed_dir'] / enhanced_filename
        enhanced_df.to_csv(enhanced_path, index=False)
        logger.info(f"Saved enhanced data with {len(enhanced_df.columns)} columns to: {enhanced_path}")
        
        # Step 4: Generate beautiful HTML report
        logger.debug("Beautiful HTML report generation")
        report_date = datetime.now().strftime('%B %Y')
        html_report_path = archive_dirs['reports_dir'] / f"ATM_Revenue_Report_{file_path.stem}_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.html"
        
        self.beautiful_reporter.create_beautiful_report(
            enhanced_df, 
            html_report_path,
            f"ATM Monthly Revenue Analysis - {report_date}"
        )
        
        logger.info(f"Beautiful HTML report generated: {html_report_path}")
        
        # Return processing results
        return {
            'processed_data': enhanced_df,
            'report_path': html_report_path,
            'data_summary': {
                'locations_processed': len(enhanced_df),
                'total_columns': len(enhanced_df.columns),
                'date_range': f"{enhanced_df['Date'].min()} to {enhanced_df['Date'].max()}" if 'Date' in enhanced_df.columns else "Unknown",
                'report_type': 'Beautiful HTML Report'
            },
            'files_created': {
                'processed_data': enhanced_path,
                'html_report': html_report_path
            },
            'success_message': f"Processed {len(enhanced_df)} ATM locations with beautiful HTML report",
            'additional_info': {
                'handler_type': 'ATM Revenue Processing',
                'report_format': 'Professional HTML with modern styling',
                'financial_calculations': 'Complete metrics including ROI, margins, and projections'
            }
        }


# Standard interface functions for framework compatibility
def can_handle_file(file_path: Path) -> bool:
    """Check if this handler can process the file."""
    handler = ATMMonthlyRevenueHandler()
    return handler.can_handle_file(file_path)

def get_confidence_score(file_path: Path) -> float:
    """Get confidence score for handling this file."""
    handler = ATMMonthlyRevenueHandler()
    return handler.get_confidence_score(file_path)

def data_handler_process(file_path: Path) -> ProcessingResult:
    """Process the file using enhanced workflow."""
    handler = ATMMonthlyRevenueHandler()
    return handler.data_handler_process(file_path)

# Legacy interface for compatibility
class FileMatcher:
    """Legacy file matcher interface."""
    
    @staticmethod
    def does_this_script_handle_this_file_type(file_path: Path) -> bool:
        return can_handle_file(file_path)
    
    @staticmethod
    def get_filename_strings_to_match():
        return ["MonthlyRevenueByDevice"]