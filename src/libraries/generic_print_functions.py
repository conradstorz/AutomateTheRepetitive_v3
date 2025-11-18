#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Generic Print Functions Library - Functional Interface

Provides functional interfaces that use the classes from print_service.py
This maintains backward compatibility for existing handlers while using
the new object-oriented printing system underneath.

For new code, consider using print_service.py classes directly.
For existing code, these functions provide the same interface as before.
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from loguru import logger

# Import the classes from print_service
from .print_service import (
    PrintManager, PrintService, PrintConfiguration, PrintResult,
    PrintRequest, PrintFormat, PrintOrientation, PrintPriority,
    PrinterInfo, PrinterStatus, get_print_service
)

# Global print manager instance
_print_manager = None

def get_print_manager() -> PrintManager:
    """Get the global print manager instance."""
    global _print_manager
    if _print_manager is None:
        _print_manager = PrintManager()
    return _print_manager

# Maintain backward compatibility with the original function names
print_manager = get_print_manager()

def get_available_printers() -> List[PrinterInfo]:
    """Get list of available printers on the system."""
    return get_print_manager().available_printers

def get_default_printer() -> Optional[PrinterInfo]:
    """Get the default printer."""
    return get_print_manager().default_printer

def print_html_file(html_path: Path, printer_name: Optional[str] = None) -> PrintResult:
    """
    Print HTML file by converting to PDF first.
    
    Args:
        html_path: Path to the HTML file to print
        printer_name: Optional specific printer name (uses default if None)
        
    Returns:
        PrintResult with success status and details
    """
    try:
        config = PrintConfiguration(printer_name=printer_name)
        return get_print_manager().print_html_file(html_path, config)
    except Exception as e:
        logger.error(f"Error in print_html_file: {e}")
        return PrintResult(
            success=False,
            message="Print operation failed",
            error_details=str(e)
        )

def convert_html_to_pdf(html_path: Path, pdf_path: Optional[Path] = None) -> Tuple[bool, Path, str]:
    """
    Convert HTML file to PDF.
    
    Args:
        html_path: Path to the HTML file
        pdf_path: Optional output path (auto-generated if None)
        
    Returns:
        Tuple of (success, pdf_path, error_message)
    """
    try:
        manager = get_print_manager()
        result_path = manager._convert_html_to_pdf(html_path, pdf_path)
        
        if result_path and result_path.exists():
            return True, result_path, "Conversion successful"
        else:
            return False, Path(), "Conversion failed"
            
    except Exception as e:
        logger.error(f"Error in convert_html_to_pdf: {e}")
        return False, Path(), str(e)

def test_printing_setup() -> Dict[str, Any]:
    """Test the complete printing setup and return diagnostic information."""
    try:
        return get_print_manager().get_diagnostics()
    except Exception as e:
        logger.error(f"Error in test_printing_setup: {e}")
        return {
            'system': 'unknown',
            'printers_found': 0,
            'default_printer': None,
            'pdf_converters_available': [],
            'error': str(e)
        }

def print_file_directly(file_path: Path, 
                       format: PrintFormat = PrintFormat.AUTO,
                       printer_name: Optional[str] = None,
                       copies: int = 1) -> bool:
    """
    Direct file printing function - creates and processes print request immediately.
    
    Args:
        file_path: Path to file to print
        format: Print format (auto-detected if AUTO)
        printer_name: Optional specific printer
        copies: Number of copies
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Create print request
        request = PrintRequest(
            file_path=file_path,
            format=format,
            printer_name=printer_name,
            copies=copies
        )
        
        # Queue and process immediately
        service = get_print_service()
        job_id = service.queue_print_request(request)
        
        if job_id == "DISABLED":
            logger.warning("Print service is disabled")
            return False
            
        # Process the queue
        results = service.process_print_queue()
        
        return results["successful"] > 0 and results["failed"] == 0
        
    except Exception as e:
        logger.error(f"Error in print_file_directly: {e}")
        return False

# Additional utility functions for backward compatibility

def create_print_config(printer_name: Optional[str] = None,
                       orientation: PrintOrientation = PrintOrientation.PORTRAIT,
                       copies: int = 1,
                       color: bool = True) -> PrintConfiguration:
    """Create a print configuration object."""
    return PrintConfiguration(
        printer_name=printer_name,
        orientation=orientation,
        copies=copies,
        color=color
    )

def get_printer_status(printer_name: str) -> PrinterStatus:
    """Get status of a specific printer."""
    for printer in get_available_printers():
        if printer.name == printer_name:
            return printer.status
    return PrinterStatus.UNKNOWN

def is_printer_available(printer_name: str) -> bool:
    """Check if a printer is available and ready."""
    status = get_printer_status(printer_name)
    return status == PrinterStatus.READY

# Export the classes for direct use
__all__ = [
    # Functions (backward compatibility)
    'get_available_printers',
    'get_default_printer', 
    'print_html_file',
    'convert_html_to_pdf',
    'test_printing_setup',
    'print_file_directly',
    'create_print_config',
    'get_printer_status',
    'is_printer_available',
    
    # Classes (for new code)
    'PrintManager',
    'PrintService',
    'PrintConfiguration',
    'PrintResult',
    'PrintRequest',
    'PrintFormat',
    'PrintOrientation',
    'PrintPriority',
    'PrinterInfo',
    'PrinterStatus',
    
    # Global instance
    'print_manager'
]

if __name__ == "__main__":
    # Test the functional interface
    print("Generic Print Functions - Functional Interface Test")
    print("=" * 50)
    
    # Test printer discovery
    printers = get_available_printers()
    default = get_default_printer()
    
    print(f"Found {len(printers)} printers")
    if default:
        print(f"Default printer: {default.name}")
    
    print("\nAll printers:")
    for printer in printers:
        status_indicator = "✓" if printer.status == PrinterStatus.READY else "✗"
        default_indicator = " (DEFAULT)" if printer.is_default else ""
        print(f"  {status_indicator} {printer.name}{default_indicator}")
    
    # Test diagnostics
    print("\nSystem diagnostics:")
    diagnostics = test_printing_setup()
    for key, value in diagnostics.items():
        if key != 'printers':  # Skip detailed printer list
            print(f"  {key}: {value}")