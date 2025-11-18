#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Print Service - Core Classes for Printing System

Comprehensive printing library for AutomateTheRepetitive framework providing:
- Printer discovery and management classes
- HTML to PDF conversion classes
- Cross-platform printing capabilities
- Environment-based printer configuration
- Request-based printing system

This is the core OOP implementation. For functional interfaces, use generic_print_functions.py
"""

import os
import platform
import subprocess
import tempfile
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
from loguru import logger

# Try to import PDF conversion libraries
try:
    import weasyprint
    WEASYPRINT_AVAILABLE = True
    logger.info("WeasyPrint PDF converter available")
except ImportError as e:
    WEASYPRINT_AVAILABLE = False
    logger.info("WeasyPrint not available - will try alternative converters")
except Exception as e:
    WEASYPRINT_AVAILABLE = False
    logger.warning(f"WeasyPrint import failed: {e}")

try:
    import pdfkit
    PDFKIT_AVAILABLE = True
    logger.info("pdfkit PDF converter available")
except ImportError:
    PDFKIT_AVAILABLE = False
    logger.info("pdfkit not available - will try alternative converters")


class PrinterStatus(Enum):
    """Printer status enumeration."""
    READY = "ready"
    BUSY = "busy"
    ERROR = "error"
    OFFLINE = "offline"
    UNKNOWN = "unknown"


class PrintFormat(Enum):
    """Supported print formats."""
    HTML = "html"
    PDF = "pdf"
    EXCEL = "excel"
    CSV = "csv"
    TEXT = "text"
    IMAGE = "image"
    AUTO = "auto"  # Framework determines best format


class PrintOrientation(Enum):
    """Print orientation options."""
    PORTRAIT = "portrait"
    LANDSCAPE = "landscape"


class PrintPriority(Enum):
    """Print job priority levels."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4


@dataclass
class PrinterInfo:
    """Information about an available printer."""
    name: str
    display_name: str
    is_default: bool
    status: PrinterStatus
    location: Optional[str] = None
    driver: Optional[str] = None
    port: Optional[str] = None
    capabilities: Optional[Dict[str, Any]] = None


@dataclass
class PrintConfiguration:
    """Print job configuration."""
    printer_name: Optional[str] = None
    orientation: PrintOrientation = PrintOrientation.PORTRAIT
    margins: Tuple[float, float, float, float] = (0.5, 0.5, 0.5, 0.5)  # top, right, bottom, left in inches
    page_size: str = "Letter"
    quality: str = "normal"  # draft, normal, high
    copies: int = 1
    color: bool = True
    duplex: bool = False
    timeout_seconds: int = 30


@dataclass
class PrintResult:
    """Result of a print operation."""
    success: bool
    message: str
    printer_used: Optional[str] = None
    pdf_path: Optional[Path] = None
    error_details: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class PrintRequest:
    """
    Represents a request to print a file or data.
    
    Handlers create these instead of directly printing,
    allowing the framework to manage all printing operations.
    """
    file_path: Path
    format: PrintFormat = PrintFormat.AUTO
    priority: PrintPriority = PrintPriority.NORMAL
    copies: int = 1
    printer_name: Optional[str] = None  # None = use default
    title: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validate print request."""
        if not self.file_path.exists():
            raise FileNotFoundError(f"Print file not found: {self.file_path}")
        
        if self.copies < 1:
            raise ValueError("Copies must be >= 1")
        
        # Auto-determine format if needed
        if self.format == PrintFormat.AUTO:
            self.format = self._determine_format()
    
    def _determine_format(self) -> PrintFormat:
        """Auto-determine print format from file extension."""
        suffix = self.file_path.suffix.lower()
        format_map = {
            '.pdf': PrintFormat.PDF,
            '.htm': PrintFormat.HTML,
            '.html': PrintFormat.HTML,
            '.xlsx': PrintFormat.EXCEL,
            '.xls': PrintFormat.EXCEL,
            '.csv': PrintFormat.CSV,
            '.txt': PrintFormat.TEXT,
            '.log': PrintFormat.TEXT
        }
        return format_map.get(suffix, PrintFormat.PDF)


@dataclass 
class PrintJob:
    """
    Internal representation of a print job being processed.
    Created by print service from PrintRequest.
    """
    request: PrintRequest
    job_id: str
    created_at: float = field(default_factory=time.time)
    status: str = "pending"
    error_message: Optional[str] = None
    started_at: Optional[float] = None
    completed_at: Optional[float] = None


class PrintManager:
    """Comprehensive print management for all handlers."""
    
    def __init__(self):
        self.system = platform.system()
        self.available_printers: List[PrinterInfo] = []
        self.default_printer: Optional[PrinterInfo] = None
        self.config = self._load_environment_config()
        self._discover_printers()
    
    def _load_environment_config(self) -> Dict[str, Any]:
        """Load printer configuration from environment variables."""
        return {
            'default_printer': os.getenv('HTML_DEFAULT_PRINTER'),
            'browser_path': os.getenv('HTML_BROWSER_PATH'),
            'print_timeout': int(os.getenv('HTML_PRINT_TIMEOUT', '30')),
            'auto_close_browser': os.getenv('HTML_AUTO_CLOSE_BROWSER', 'true').lower() == 'true',
            'print_orientation': os.getenv('HTML_PRINT_ORIENTATION', 'portrait'),
            'print_margins': os.getenv('HTML_PRINT_MARGIN', '0.5in'),
            'output_directory': os.getenv('HTML_OUTPUT_DIRECTORY', './temp_pdfs'),
            'convert_to_pdf': os.getenv('HTML_CONVERT_TO_PDF', 'true').lower() == 'true',
            'pdf_converter': os.getenv('HTML_PDF_CONVERTER', 'auto'),  # auto, weasyprint, wkhtmltopdf, chrome
        }
        
    def _discover_printers(self) -> List[PrinterInfo]:
        """Discover all available printers on the system."""
        try:
            if self.system == "Windows":
                return self._discover_windows_printers()
            elif self.system == "Linux":
                return self._discover_linux_printers()
            elif self.system == "Darwin":
                return self._discover_macos_printers()
            else:
                logger.error(f"Printer discovery not supported on {self.system}")
                return []
        except Exception as e:
            logger.error(f"Error discovering printers: {e}")
            return []
    
    def _discover_windows_printers(self) -> List[PrinterInfo]:
        """Discover Windows printers using WMI and PowerShell."""
        printers = []
        
        try:
            # Use PowerShell to get detailed printer information
            cmd = [
                "powershell", "-NoProfile", "-Command",
                "Get-WmiObject -Query 'SELECT * FROM Win32_Printer' | ConvertTo-Json"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            if result.stdout.strip():
                printer_data = json.loads(result.stdout)
                
                # Handle single printer vs multiple printers
                if isinstance(printer_data, dict):
                    printer_data = [printer_data]
                
                for printer in printer_data:
                    status = self._map_windows_printer_status(printer.get('PrinterStatus', 0))
                    
                    printer_info = PrinterInfo(
                        name=printer.get('Name', ''),
                        display_name=printer.get('Caption', printer.get('Name', '')),
                        is_default=printer.get('Default', False),
                        status=status,
                        location=printer.get('Location'),
                        driver=printer.get('DriverName'),
                        port=printer.get('PortName'),
                        capabilities={
                            'color': printer.get('Capabilities'),
                            'resolution': printer.get('HorizontalResolution'),
                            'paper_sizes': printer.get('PaperSizesSupported')
                        }
                    )
                    
                    printers.append(printer_info)
                    
                    if printer_info.is_default:
                        self.default_printer = printer_info
                        
        except subprocess.CalledProcessError as e:
            logger.warning(f"PowerShell printer discovery failed: {e}")
            # Fallback to simpler method
            printers = self._discover_windows_printers_fallback()
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse printer JSON: {e}")
            printers = self._discover_windows_printers_fallback()
            
        self.available_printers = printers
        return printers
    
    def _map_windows_printer_status(self, status_code: int) -> PrinterStatus:
        """Map Windows printer status codes to PrinterStatus enum."""
        status_map = {
            3: PrinterStatus.READY,
            4: PrinterStatus.ERROR,
            5: PrinterStatus.ERROR,
            6: PrinterStatus.OFFLINE,
            7: PrinterStatus.OFFLINE
        }
        return status_map.get(status_code, PrinterStatus.UNKNOWN)
    
    def _discover_windows_printers_fallback(self) -> List[PrinterInfo]:
        """Fallback Windows printer discovery using simple wmic."""
        printers = []
        try:
            result = subprocess.run(
                ['wmic', 'printer', 'get', 'name,default', '/format:csv'],
                capture_output=True, text=True, check=True
            )
            
            for line in result.stdout.strip().split('\n')[1:]:  # Skip header
                if line.strip():
                    parts = line.split(',')
                    if len(parts) >= 3:
                        name = parts[2].strip()
                        is_default = parts[1].strip().upper() == 'TRUE'
                        
                        printer_info = PrinterInfo(
                            name=name,
                            display_name=name,
                            is_default=is_default,
                            status=PrinterStatus.UNKNOWN
                        )
                        printers.append(printer_info)
                        
                        if is_default:
                            self.default_printer = printer_info
                            
        except subprocess.CalledProcessError as e:
            logger.error(f"Fallback printer discovery failed: {e}")
            
        return printers
    
    def _discover_linux_printers(self) -> List[PrinterInfo]:
        """Discover Linux printers using CUPS lpstat."""
        printers = []
        try:
            result = subprocess.run(['lpstat', '-p'], capture_output=True, text=True, check=True)
            
            for line in result.stdout.strip().split('\n'):
                if line.startswith('printer '):
                    parts = line.split(' ')
                    if len(parts) >= 2:
                        name = parts[1]
                        # Check if enabled/disabled
                        status = PrinterStatus.READY if 'enabled' in line else PrinterStatus.OFFLINE
                        
                        printer_info = PrinterInfo(
                            name=name,
                            display_name=name,
                            is_default=False,  # Will set default separately
                            status=status
                        )
                        printers.append(printer_info)
                        
        except subprocess.CalledProcessError as e:
            logger.error(f"Linux printer discovery failed: {e}")
            
        # Get default printer
        try:
            result = subprocess.run(['lpstat', '-d'], capture_output=True, text=True, check=True)
            for line in result.stdout.strip().split('\n'):
                if 'system default destination:' in line:
                    default_name = line.split(':')[1].strip()
                    for printer in printers:
                        if printer.name == default_name:
                            printer.is_default = True
                            self.default_printer = printer
                            break
        except subprocess.CalledProcessError:
            pass
            
        self.available_printers = printers
        return printers
    
    def _discover_macos_printers(self) -> List[PrinterInfo]:
        """Discover macOS printers using lpstat."""
        # Similar to Linux implementation
        return self._discover_linux_printers()
    
    def print_html_file(self, html_path: Path, config: Optional[PrintConfiguration] = None) -> PrintResult:
        """Print HTML file by converting to PDF first."""
        if config is None:
            config = PrintConfiguration()
            
        try:
            # Convert HTML to PDF
            pdf_path = self._convert_html_to_pdf(html_path)
            
            if pdf_path and pdf_path.exists():
                # Print the PDF
                success = self._print_pdf_file(pdf_path, config)
                
                return PrintResult(
                    success=success,
                    message="HTML file printed successfully" if success else "Print failed",
                    printer_used=config.printer_name or (self.default_printer.name if self.default_printer else "unknown"),
                    pdf_path=pdf_path
                )
            else:
                return PrintResult(
                    success=False,
                    message="Failed to convert HTML to PDF",
                    error_details="PDF conversion failed"
                )
                
        except Exception as e:
            logger.error(f"Error printing HTML file: {e}")
            return PrintResult(
                success=False,
                message="Print operation failed",
                error_details=str(e)
            )
    
    def _convert_html_to_pdf(self, html_path: Path, output_path: Optional[Path] = None) -> Optional[Path]:
        """Convert HTML file to PDF using available converters."""
        if output_path is None:
            output_path = html_path.with_suffix('.pdf')
            
        # Try WeasyPrint first
        if WEASYPRINT_AVAILABLE:
            try:
                weasyprint.HTML(filename=str(html_path)).write_pdf(str(output_path))
                logger.info(f"Converted HTML to PDF using WeasyPrint: {output_path}")
                return output_path
            except Exception as e:
                logger.warning(f"WeasyPrint conversion failed: {e}")
        
        # Try wkhtmltopdf
        try:
            subprocess.run([
                'wkhtmltopdf', str(html_path), str(output_path)
            ], check=True, capture_output=True)
            logger.info(f"Converted HTML to PDF using wkhtmltopdf: {output_path}")
            return output_path
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            logger.warning(f"wkhtmltopdf conversion failed: {e}")
        
        # Try Chrome headless
        try:
            subprocess.run([
                'chrome', '--headless', '--disable-gpu', '--print-to-pdf=' + str(output_path),
                '--no-pdf-header-footer', str(html_path)
            ], check=True, capture_output=True)
            logger.info(f"Converted HTML to PDF using Chrome: {output_path}")
            return output_path
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            logger.warning(f"Chrome conversion failed: {e}")
            
        logger.error("All PDF conversion methods failed")
        return None
    
    def _print_pdf_file(self, pdf_path: Path, config: PrintConfiguration) -> bool:
        """Print PDF file using system print command."""
        try:
            if self.system == "Windows":
                # Windows print command
                cmd = ['powershell', '-Command', f'Start-Process -FilePath "{pdf_path}" -Verb Print']
                subprocess.run(cmd, check=True, timeout=config.timeout_seconds)
                return True
                
            else:
                # Unix/Linux print command
                cmd = ['lpr']
                if config.printer_name:
                    cmd.extend(['-P', config.printer_name])
                if config.copies > 1:
                    cmd.extend(['-#', str(config.copies)])
                cmd.append(str(pdf_path))
                
                subprocess.run(cmd, check=True, timeout=config.timeout_seconds)
                return True
                
        except subprocess.CalledProcessError as e:
            logger.error(f"Print command failed: {e}")
            return False
        except subprocess.TimeoutExpired:
            logger.error("Print command timed out")
            return False
            
        return False
    
    def get_diagnostics(self) -> Dict[str, Any]:
        """Get comprehensive diagnostics about the printing system."""
        return {
            'system': self.system,
            'printers_found': len(self.available_printers),
            'default_printer': self.default_printer.name if self.default_printer else None,
            'pdf_converters_available': self._get_available_converters(),
            'environment_config': self.config,
            'printers': [
                {
                    'name': p.name,
                    'display_name': p.display_name,
                    'is_default': p.is_default,
                    'status': p.status.value
                } for p in self.available_printers
            ]
        }
    
    def _get_available_converters(self) -> List[str]:
        """Check which PDF converters are available."""
        converters = []
        
        if WEASYPRINT_AVAILABLE:
            converters.append('weasyprint')
            
        # Check for external converters
        for converter, command in [
            ('chrome', ['chrome', '--version']),
            ('wkhtmltopdf', ['wkhtmltopdf', '--version']),
        ]:
            try:
                subprocess.run(command, capture_output=True, check=True)
                converters.append(converter)
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass
                
        return converters


class PrintService:
    """
    Centralized print service that handles all printing operations.
    
    Handlers submit PrintRequests, this service executes them.
    """
    
    def __init__(self, config_path: Optional[Path] = None):
        self.print_queue: List[PrintJob] = []
        self.completed_jobs: List[PrintJob] = []
        self.config = self._load_config(config_path)
        self.job_counter = 0
        self.print_manager = PrintManager()
        
    def _load_config(self, config_path: Optional[Path]) -> Dict[str, Any]:
        """Load print configuration from file or use defaults."""
        default_config = {
            "enabled": True,
            "max_retries": 3,
            "timeout_seconds": 60,
            "formats_enabled": {
                "pdf": True,
                "html": True,
                "excel": True, 
                "csv": True,
                "text": True
            }
        }
        
        if config_path and config_path.exists():
            # TODO: Implement config file loading
            pass
            
        return default_config
    
    def queue_print_request(self, request: PrintRequest) -> str:
        """
        Queue a print request for processing.
        
        Args:
            request: PrintRequest to queue
            
        Returns:
            job_id: Unique identifier for tracking the print job
        """
        if not self.config["enabled"]:
            return "DISABLED"
            
        self.job_counter += 1
        job_id = f"print_{self.job_counter:06d}"
        
        job = PrintJob(
            request=request,
            job_id=job_id
        )
        
        # Insert by priority (higher priority first)
        inserted = False
        for i, existing_job in enumerate(self.print_queue):
            if request.priority.value > existing_job.request.priority.value:
                self.print_queue.insert(i, job)
                inserted = True
                break
        
        if not inserted:
            self.print_queue.append(job)
            
        return job_id
    
    def process_print_queue(self) -> Dict[str, Any]:
        """
        Process all pending print jobs.
        
        Returns:
            Summary of processing results
        """
        results = {
            "processed": 0,
            "successful": 0,
            "failed": 0,
            "errors": []
        }
        
        while self.print_queue:
            job = self.print_queue.pop(0)
            job.started_at = time.time()
            
            try:
                self._execute_print_job(job)
                job.status = "completed"
                job.completed_at = time.time()
                results["successful"] += 1
                
            except Exception as e:
                job.status = "failed"
                job.error_message = str(e)
                job.completed_at = time.time()
                results["failed"] += 1
                results["errors"].append(f"Job {job.job_id}: {str(e)}")
            
            self.completed_jobs.append(job)
            results["processed"] += 1
        
        return results
    
    def _execute_print_job(self, job: PrintJob):
        """Execute a single print job."""
        request = job.request
        
        # Create print configuration
        config = PrintConfiguration(
            printer_name=request.printer_name,
            copies=request.copies
        )
        
        # Execute based on format
        if request.format == PrintFormat.HTML:
            result = self.print_manager.print_html_file(request.file_path, config)
            if not result.success:
                raise Exception(result.error_details or result.message)
        elif request.format == PrintFormat.PDF:
            success = self.print_manager._print_pdf_file(request.file_path, config)
            if not success:
                raise Exception("PDF print failed")
        else:
            raise ValueError(f"Unsupported print format: {request.format}")
    
    def get_job_status(self, job_id: str) -> Optional[PrintJob]:
        """Get status of a specific print job."""
        # Check pending jobs
        for job in self.print_queue:
            if job.job_id == job_id:
                return job
        
        # Check completed jobs
        for job in self.completed_jobs:
            if job.job_id == job_id:
                return job
        
        return None
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get current print queue status."""
        return {
            "pending_jobs": len(self.print_queue),
            "completed_jobs": len(self.completed_jobs),
            "enabled": self.config["enabled"],
            "default_printer": self.config["default_printer"]
        }

# Global print service instance (singleton pattern)
_print_service = None

def get_print_service(config_path: Optional[Path] = None) -> PrintService:
    """Get the global print service instance."""
    global _print_service
    if _print_service is None:
        _print_service = PrintService(config_path)
    return _print_service

# Convenience functions for handlers
def create_print_request(file_path: Path, 
                        format: PrintFormat = PrintFormat.AUTO,
                        priority: PrintPriority = PrintPriority.NORMAL,
                        copies: int = 1,
                        title: Optional[str] = None) -> PrintRequest:
    """Convenience function for handlers to create print requests."""
    return PrintRequest(
        file_path=file_path,
        format=format,
        priority=priority,
        copies=copies,
        title=title or f"Print job for {file_path.name}"
    )

def queue_print_job(file_path: Path, 
                   format: PrintFormat = PrintFormat.AUTO,
                   priority: PrintPriority = PrintPriority.NORMAL,
                   copies: int = 1) -> str:
    """
    Convenience function for handlers to queue print jobs directly.
    
    Returns:
        job_id for tracking the print job
    """
    request = create_print_request(file_path, format, priority, copies)
    return get_print_service().queue_print_request(request)

if __name__ == "__main__":
    # Example usage
    print("Print Request System Example")
    print("=" * 40)
    
    # Create a print service
    service = PrintService()
    
    # Example print requests (would normally come from handlers)
    test_file = Path("test_output.xlsx")
    if not test_file.exists():
        test_file.write_text("Test content")
    
    request1 = PrintRequest(
        file_path=test_file,
        format=PrintFormat.EXCEL,
        priority=PrintPriority.HIGH,
        title="Monthly Report"
    )
    
    request2 = PrintRequest(
        file_path=test_file,
        format=PrintFormat.PDF,
        priority=PrintPriority.NORMAL,
        copies=2,
        title="Transaction Summary"
    )
    
    # Queue the requests
    job1 = service.queue_print_request(request1)
    job2 = service.queue_print_request(request2)
    
    print(f"Queued jobs: {job1}, {job2}")
    print(f"Queue status: {service.get_queue_status()}")
    
    # Clean up test file
    if test_file.exists():
        test_file.unlink()