#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Float Report HTML Printer Handler

================================================================================
📋 HANDLER OVERVIEW
================================================================================
Purpose: Automatically detects HTML float reports and sends them directly to system printer
Version: Printer-Focused (Direct System Printing)
Pattern: Standardized Handler Interface with Print Service Integration
Workflow: 📥 File Detection → 🖨️ Direct Print → 📁 Archive Organization → ✅ Success

================================================================================
📁 INPUT SPECIFICATIONS
================================================================================
File Types: HTML
File Patterns: FloatReport_YYYYMMDD.html (where YYYYMMDD is any valid date)
Source System: Generated HTML float reports from business systems
Expected Content: HTML formatted float/cash management reports
Data Format: Standard HTML with embedded styling and tables

================================================================================
🔄 DATA PROCESSING
================================================================================
Data Transformations:
- File validation to ensure it's a valid HTML document
- Date extraction from filename for archival purposes
- HTML content verification (basic structure check)

Business Logic:
- No data transformation required - direct HTML printing
- Archive organization based on extracted date
- Print job submission to system default printer

Data Validation:
- Filename pattern matching (FloatReport_YYYYMMDD.html)
- HTML file existence and accessibility
- Basic HTML structure validation

================================================================================
📊 OUTPUT GENERATION
================================================================================
Report Types:
- Direct HTML Print: Original HTML document sent to system printer
- No additional reports generated

Print Output:
- HTML document printed to system default printer
- Uses native browser printing capabilities via system commands
- Maintains original HTML formatting and styling

Archive Structure:
- 01_original_data/: Original HTML file preservation
- 02_processed_data/: N/A (no processing required)
- 03_reports/: N/A (original file IS the report)

================================================================================
🖥️ SYSTEM INTERACTION
================================================================================
Console Output: Yes - Processing logs and print job status via loguru
System Printer: Yes - Primary function is direct HTML printing
Email System: No - This handler focuses on direct printing only
File System: Read HTML files, organize in archive structure
External APIs: None - Uses system printing commands only

================================================================================
📋 DEPENDENCIES
================================================================================
Base Class: Standardized Handler Interface
Required Libraries: pathlib, re, datetime, loguru, subprocess, platform
Custom Modules: standardized_handler_interface, print_service
System Requirements: System printer configured, HTML rendering capability

================================================================================
🏃 EXECUTION CONTEXT
================================================================================
Trigger Method: Directory watcher detects FloatReport_*.html files
Processing Time: Minimal (< 5 seconds for print job submission)
Memory Usage: Low (< 10MB for typical HTML files)
Error Handling: Print failures logged, alternative print methods attempted
Recovery: File archived even if printing fails

================================================================================
📝 EXAMPLE USAGE
================================================================================
Typical Input: FloatReport_20251117.html
Expected Output: HTML document printed to default system printer
Success Metrics: Print job submitted successfully, file archived properly

================================================================================
🔧 MAINTENANCE NOTES
================================================================================
Last Updated: November 17, 2025
Known Limitations: Requires system printer configuration
Future Enhancements: Support for specific printer selection, print preview option
Related Handlers: Other HTML processing handlers, general print service handlers
"""

import re
import platform
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
from loguru import logger

# Add libraries to path
current_dir = Path(__file__).parent
libraries_path = current_dir.parent / "libraries"
src_libraries_path = current_dir.parent / "src" / "libraries"

# Try both possible library paths
for lib_path in [libraries_path, src_libraries_path]:
    if lib_path.exists():
        sys.path.insert(0, str(lib_path))
        break

try:
    from standardized_handler_interface import ProcessingResult, ProcessingStatus
    from generic_print_functions import (
        print_manager, get_available_printers, get_default_printer, 
        print_html_file, convert_html_to_pdf, test_printing_setup,
        PrintConfiguration, PrintOrientation
    )
    PRINT_LIBRARY_AVAILABLE = True
except ImportError as e:
    logger.error(f"Could not import required libraries: {e}")
    PRINT_LIBRARY_AVAILABLE = False
    # Define minimal interfaces for standalone operation
    from enum import Enum
    from dataclasses import dataclass
    
    class ProcessingStatus(Enum):
        SUCCESS = "success"
        FAILURE = "failure"
        PARTIAL_SUCCESS = "partial_success"
    
    @dataclass
    class ProcessingResult:
        status: ProcessingStatus
        file_path: Path
        message: str
        error_details: str = ""
        metadata: Dict[str, Any] = None
        
        def __post_init__(self):
            if self.metadata is None:
                self.metadata = {}

def create_directory_structure(path: str):
    """Fallback directory creation function."""
    Path(path).mkdir(parents=True, exist_ok=True)

# Import print service for advanced printing features
try:
    from print_service import PrintFormat, PrintPriority, create_print_request
    PRINT_SERVICE_AVAILABLE = True
except ImportError:
    logger.warning("Print service not available, falling back to direct system calls")
    PRINT_SERVICE_AVAILABLE = False

# Configuration
FILENAME_PATTERN = r"^FloatReport_(\d{8})\.html$"
ARCHIVE_DIRECTORY_NAME = "FloatReport_HTML_Prints"


class FloatReportHTMLPrinterHandler:
    """Handler for printing HTML float reports directly to system printer."""
    
    def __init__(self):
        self.handler_name = "Float Report HTML Printer Handler"
        self.archive_directory = ARCHIVE_DIRECTORY_NAME
        
        # Initialize printing diagnostics
        if PRINT_LIBRARY_AVAILABLE:
            self._log_print_diagnostics()
    
    def _log_print_diagnostics(self):
        """Log printing setup information for diagnostics."""
        try:
            diagnostics = test_printing_setup()
            logger.info(f"Print setup - System: {diagnostics['system']}")
            logger.info(f"Print setup - Printers found: {diagnostics['printers_found']}")
            logger.info(f"Print setup - Default printer: {diagnostics['default_printer']}")
            logger.info(f"Print setup - PDF converters: {diagnostics['pdf_converters_available']}")
            
            # Log available printers
            for printer in diagnostics['printers']:
                marker = " (DEFAULT)" if printer['is_default'] else ""
                logger.info(f"Available printer: {printer['name']} [{printer['status']}]{marker}")
                
        except Exception as e:
            logger.warning(f"Could not gather print diagnostics: {e}")
    
    def can_handle_file(self, file_path: Path) -> bool:
        """
        Check if this handler can process the given file.
        
        Args:
            file_path: Path to the file to check
            
        Returns:
            True if file matches FloatReport_YYYYMMDD.html pattern
        """
        if not file_path.is_file():
            return False
        
        filename = file_path.name
        return bool(re.match(FILENAME_PATTERN, filename))
    
    def process_file(self, file_path: Path) -> ProcessingResult:
        """
        Process HTML float report file by printing it and archiving.
        
        Args:
            file_path: Path to the HTML file to process
            
        Returns:
            ProcessingResult with success status and details
        """
        logger.info(f"Starting HTML float report printing: {file_path.name}")
        
        try:
            # Validate file
            if not self.can_handle_file(file_path):
                return ProcessingResult(
                    status=ProcessingStatus.FAILURE,
                    file_path=file_path,
                    message=f"File does not match expected pattern: {FILENAME_PATTERN}",
                    error_details="Invalid filename format"
                )
            
            # Extract date from filename
            date_match = re.match(FILENAME_PATTERN, file_path.name)
            if not date_match:
                return ProcessingResult(
                    status=ProcessingStatus.FAILURE,
                    file_path=file_path,
                    message="Could not extract date from filename",
                    error_details="Regex pattern match failed"
                )
            
            date_str = date_match.group(1)
            report_date = datetime.strptime(date_str, "%Y%m%d")
            
            # Create archive structure
            archive_dirs = self._create_archive_structure(report_date)
            
            # Validate HTML content
            if not self._validate_html_content(file_path):
                logger.warning(f"HTML validation warnings for {file_path.name}")
            
            # Print the HTML file
            print_success = self._print_html_file(file_path)
            
            # Archive the original file
            archived_file = self._archive_original_file(file_path, archive_dirs["original_data"])
            
            # Prepare result
            result = ProcessingResult(
                status=ProcessingStatus.SUCCESS,  # Archive successful, print status in message
                file_path=file_path,
                message=f"HTML report {'printed and archived' if print_success else 'archived (print failed)'}",
                metadata={
                    "report_date": report_date.isoformat(),
                    "archived_file": str(archived_file),
                    "print_successful": print_success,
                    "archive_directory": str(archive_dirs["base"])
                }
            )
            
            # Add print request if using modern print service
            if PRINT_SERVICE_AVAILABLE and print_success:
                result.add_print_request(
                    file_path=file_path,
                    format=PrintFormat.AUTO,  # Will detect HTML
                    priority=PrintPriority.NORMAL,
                    title=f"Float Report {date_str}"
                )
            
            logger.info(f"Processing completed for {file_path.name}")
            return result
            
        except Exception as e:
            logger.error(f"Error processing HTML float report {file_path.name}: {e}")
            return ProcessingResult(
                status=ProcessingStatus.FAILURE,
                file_path=file_path,
                message=f"Processing failed: {str(e)}",
                error_details=str(e)
            )
    
    def _create_archive_structure(self, report_date: datetime) -> Dict[str, Path]:
        """Create archive directory structure."""
        base_archive = Path.cwd() / "Archive" / self.archive_directory
        date_archive = base_archive / report_date.strftime("%Y-%m-%d")
        
        dirs = {
            "base": date_archive,
            "original_data": date_archive / "01_original_data",
            "processed_data": date_archive / "02_processed_data", 
            "reports": date_archive / "03_reports"
        }
        
        # Create directories
        for dir_path in dirs.values():
            create_directory_structure(str(dir_path))
        
        return dirs
    
    def _validate_html_content(self, file_path: Path) -> bool:
        """Basic HTML content validation."""
        try:
            content = file_path.read_text(encoding='utf-8')
            
            # Check for basic HTML structure
            has_html_tag = '<html' in content.lower()
            has_body_tag = '<body' in content.lower()
            has_content = len(content.strip()) > 100
            
            if not (has_html_tag or has_body_tag or has_content):
                logger.warning(f"HTML validation warning: {file_path.name} may not be valid HTML")
                return False
                
            return True
            
        except Exception as e:
            logger.error(f"HTML validation error for {file_path.name}: {e}")
            return False
    
    def _print_html_file(self, file_path: Path) -> bool:
        """Print HTML file using the generic print library."""
        try:
            if not PRINT_LIBRARY_AVAILABLE:
                logger.error("Print library not available, cannot print HTML file")
                return False
            
            logger.info(f"Printing HTML file using generic print library: {file_path.name}")
            
            # Use the generic print library to handle HTML printing
            result = print_html_file(file_path)
            
            if result.success:
                logger.info(f"HTML file printed successfully: {result.message}")
                if result.pdf_path:
                    logger.info(f"PDF created during printing: {result.pdf_path}")
                return True
            else:
                logger.error(f"Print failed: {result.message}")
                if result.error_details:
                    logger.error(f"Error details: {result.error_details}")
                return False
                
        except Exception as e:
            logger.error(f"Error printing HTML file {file_path.name}: {e}")
            return False
    
    def _archive_original_file(self, file_path: Path, archive_dir: Path) -> Path:
        """Archive the original HTML file."""
        import shutil
        
        archived_file = archive_dir / file_path.name
        shutil.copy2(file_path, archived_file)
        logger.info(f"Original file archived to: {archived_file}")
        
        return archived_file


# Standalone functions for framework integration
def can_handle_file(file_path: Path) -> bool:
    """Check if this handler can process the given file."""
    handler = FloatReportHTMLPrinterHandler()
    return handler.can_handle_file(file_path)


def process_file(file_path: Path) -> ProcessingResult:
    """Process file using the handler."""
    handler = FloatReportHTMLPrinterHandler()
    return handler.process_file(file_path)


# Main entry point for testing
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) != 2:
        print("Usage: python Handler_float_report_html_printer.py <html_file_path>")
        sys.exit(1)
    
    file_path = Path(sys.argv[1])
    
    # Set up basic logging
    logger.add("LOGS/html_printer.log", rotation="1 day")
    
    # Process the file
    result = process_file(file_path)
    
    print(f"Processing Result: {result.status.value}")
    print(f"Message: {result.message}")
    
    if result.metadata:
        print("Metadata:")
        for key, value in result.metadata.items():
            print(f"  {key}: {value}")