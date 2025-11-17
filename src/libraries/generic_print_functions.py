#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Generic Print Functions Library

Comprehensive printing library for AutomateTheRepetitive framework providing:
- Printer discovery and management
- HTML to PDF conversion
- Cross-platform printing capabilities
- Environment-based printer configuration
- Standardized printing interface for all handlers

This library centralizes all printing functionality to ensure consistent
behavior across all handlers that need printing capabilities.
"""

import os
import platform
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
from loguru import logger
import json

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
    TEXT = "text"
    IMAGE = "image"


class PrintOrientation(Enum):
    """Print orientation options."""
    PORTRAIT = "portrait"
    LANDSCAPE = "landscape"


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


class GenericPrintManager:
    """Comprehensive print management for all handlers."""
    
    def __init__(self):
        self.system = platform.system()
        self.available_printers: List[PrinterInfo] = []
        self.default_printer: Optional[PrinterInfo] = None
        self._load_environment_config()
        self._discover_printers()
    
    def _load_environment_config(self):
        """Load printer configuration from environment variables."""
        self.config = {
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
    
    def _discover_windows_printers_fallback(self) -> List[PrinterInfo]:
        """Fallback method for Windows printer discovery."""
        printers = []
        try:
            # Simple PowerShell command to get printer names
            cmd = ["powershell", "-NoProfile", "-Command", "Get-Printer | Select-Object Name"]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            lines = result.stdout.strip().split('\n')[2:]  # Skip headers
            for line in lines:
                printer_name = line.strip()
                if printer_name and printer_name != '----':
                    printers.append(PrinterInfo(
                        name=printer_name,
                        display_name=printer_name,
                        is_default=False,
                        status=PrinterStatus.UNKNOWN
                    ))
                    
        except Exception as e:
            logger.error(f"Fallback printer discovery failed: {e}")
            
        return printers
    
    def _discover_linux_printers(self) -> List[PrinterInfo]:
        """Discover Linux printers using CUPS."""
        printers = []
        
        try:
            # Use lpstat to get printer information
            result = subprocess.run(['lpstat', '-p', '-d'], capture_output=True, text=True, check=True)
            
            default_printer = None
            current_printers = {}
            
            for line in result.stdout.split('\n'):
                line = line.strip()
                
                if line.startswith('printer'):
                    # Parse: printer PrinterName is idle/busy. enabled since...
                    parts = line.split()
                    if len(parts) >= 4:
                        printer_name = parts[1]
                        status_text = parts[3].rstrip('.')
                        
                        status = PrinterStatus.READY if status_text == "idle" else PrinterStatus.BUSY
                        
                        current_printers[printer_name] = PrinterInfo(
                            name=printer_name,
                            display_name=printer_name,
                            is_default=False,
                            status=status
                        )
                        
                elif line.startswith('system default destination:'):
                    # Parse: system default destination: PrinterName
                    default_printer = line.split(':')[1].strip()
            
            # Mark default printer
            if default_printer and default_printer in current_printers:
                current_printers[default_printer].is_default = True
                self.default_printer = current_printers[default_printer]
            
            printers = list(current_printers.values())
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to discover Linux printers: {e}")
        except Exception as e:
            logger.error(f"Error parsing Linux printer information: {e}")
            
        self.available_printers = printers
        return printers
    
    def _discover_macos_printers(self) -> List[PrinterInfo]:
        """Discover macOS printers using system commands."""
        printers = []
        
        try:
            # Use lpstat to get printer information on macOS
            result = subprocess.run(['lpstat', '-p', '-d'], capture_output=True, text=True, check=True)
            
            # Similar parsing to Linux
            # macOS uses CUPS like Linux
            return self._discover_linux_printers()
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to discover macOS printers: {e}")
            
        self.available_printers = printers
        return printers
    
    def _map_windows_printer_status(self, status_code: int) -> PrinterStatus:
        """Map Windows printer status codes to our enum."""
        status_mapping = {
            0: PrinterStatus.UNKNOWN,
            1: PrinterStatus.READY,
            2: PrinterStatus.READY,
            3: PrinterStatus.READY,
            4: PrinterStatus.ERROR,
            5: PrinterStatus.ERROR,
            6: PrinterStatus.ERROR,
            7: PrinterStatus.OFFLINE
        }
        return status_mapping.get(status_code, PrinterStatus.UNKNOWN)
    
    def get_available_printers(self) -> List[PrinterInfo]:
        """Get list of all available printers."""
        return self.available_printers
    
    def get_default_printer(self) -> Optional[PrinterInfo]:
        """Get the system default printer."""
        return self.default_printer
    
    def get_configured_printer(self) -> Optional[PrinterInfo]:
        """Get the printer configured in environment variables."""
        if self.config['default_printer']:
            for printer in self.available_printers:
                if printer.name == self.config['default_printer']:
                    return printer
        return self.default_printer
    
    def convert_html_to_pdf(self, html_path: Path, pdf_path: Optional[Path] = None, 
                           config: Optional[PrintConfiguration] = None) -> Tuple[bool, Path, str]:
        """
        Convert HTML file to PDF using the best available method.
        
        Returns:
            Tuple of (success, pdf_path, message)
        """
        if pdf_path is None:
            pdf_path = html_path.with_suffix('.pdf')
        
        if config is None:
            config = PrintConfiguration()
        
        converter = self.config['pdf_converter']
        
        # Try converters in order of preference
        converters_to_try = []
        
        if converter == 'auto':
            if WEASYPRINT_AVAILABLE:
                converters_to_try.append('weasyprint')
            converters_to_try.extend(['chrome', 'wkhtmltopdf'])
        else:
            converters_to_try = [converter]
        
        for conv in converters_to_try:
            try:
                if conv == 'weasyprint' and WEASYPRINT_AVAILABLE:
                    success, message = self._convert_with_weasyprint(html_path, pdf_path, config)
                elif conv == 'chrome':
                    success, message = self._convert_with_chrome(html_path, pdf_path, config)
                elif conv == 'wkhtmltopdf':
                    success, message = self._convert_with_wkhtmltopdf(html_path, pdf_path, config)
                else:
                    continue
                    
                if success:
                    return True, pdf_path, message
                    
            except Exception as e:
                logger.warning(f"PDF conversion with {conv} failed: {e}")
                continue
        
        return False, pdf_path, "All PDF conversion methods failed"
    
    def _convert_with_weasyprint(self, html_path: Path, pdf_path: Path, 
                                config: PrintConfiguration) -> Tuple[bool, str]:
        """Convert HTML to PDF using WeasyPrint."""
        try:
            html_doc = weasyprint.HTML(filename=str(html_path))
            html_doc.write_pdf(str(pdf_path))
            return True, "PDF converted successfully with WeasyPrint"
        except Exception as e:
            return False, f"WeasyPrint conversion failed: {e}"
    
    def _convert_with_chrome(self, html_path: Path, pdf_path: Path,
                           config: PrintConfiguration) -> Tuple[bool, str]:
        """Convert HTML to PDF using Chrome/Chromium headless."""
        try:
            # Try different Chrome/Chromium executable names
            chrome_paths = [
                self.config.get('browser_path'),
                'chrome',
                'chromium',
                'google-chrome',
                'chromium-browser',
                '/usr/bin/google-chrome',
                '/usr/bin/chromium',
                'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
                'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe'
            ]
            
            chrome_exe = None
            for path in chrome_paths:
                if path and Path(path).exists():
                    chrome_exe = path
                    break
                elif path:
                    try:
                        subprocess.run([path, '--version'], capture_output=True, check=True)
                        chrome_exe = path
                        break
                    except (subprocess.CalledProcessError, FileNotFoundError):
                        continue
            
            if not chrome_exe:
                return False, "Chrome/Chromium not found"
            
            # Convert paths to absolute paths
            html_path_abs = html_path.resolve()
            pdf_path_abs = pdf_path.resolve()
            
            # Build Chrome command
            cmd = [
                chrome_exe,
                '--headless',
                '--disable-gpu',
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-web-security',
                '--disable-features=VizDisplayCompositor',
                f'--print-to-pdf={pdf_path_abs}',
                '--print-to-pdf-no-header',
                str(html_path_abs)
            ]
            
            logger.info(f"Running Chrome PDF conversion: {' '.join(cmd)}")
            
            result = subprocess.run(cmd, capture_output=True, text=True, 
                                  timeout=config.timeout_seconds, check=True)
            
            # Check if PDF was created and has content
            if pdf_path_abs.exists() and pdf_path_abs.stat().st_size > 0:
                return True, "PDF converted successfully with Chrome"
            else:
                return False, f"Chrome conversion completed but PDF not found or empty. Command output: {result.stdout} {result.stderr}"
                
        except subprocess.TimeoutExpired:
            return False, "Chrome conversion timed out"
        except subprocess.CalledProcessError as e:
            return False, f"Chrome conversion failed: {e}. Stdout: {e.stdout}, Stderr: {e.stderr}"
        except Exception as e:
            return False, f"Chrome conversion error: {e}"
    
    def _convert_with_wkhtmltopdf(self, html_path: Path, pdf_path: Path,
                                 config: PrintConfiguration) -> Tuple[bool, str]:
        """Convert HTML to PDF using wkhtmltopdf."""
        try:
            cmd = [
                'wkhtmltopdf',
                '--page-size', config.page_size,
                '--orientation', config.orientation.value,
                '--margin-top', f'{config.margins[0]}in',
                '--margin-right', f'{config.margins[1]}in',
                '--margin-bottom', f'{config.margins[2]}in',
                '--margin-left', f'{config.margins[3]}in',
                str(html_path),
                str(pdf_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True,
                                  timeout=config.timeout_seconds, check=True)
            
            return True, "PDF converted successfully with wkhtmltopdf"
            
        except subprocess.CalledProcessError as e:
            return False, f"wkhtmltopdf conversion failed: {e}"
        except subprocess.TimeoutExpired:
            return False, "wkhtmltopdf conversion timed out"
        except FileNotFoundError:
            return False, "wkhtmltopdf not found on system"
        except Exception as e:
            return False, f"wkhtmltopdf error: {e}"
    
    def print_file(self, file_path: Path, config: Optional[PrintConfiguration] = None,
                   convert_html: bool = True) -> PrintResult:
        """
        Print a file (HTML, PDF, etc.) to the configured or default printer.
        
        Args:
            file_path: Path to the file to print
            config: Print configuration, uses defaults if None
            convert_html: Whether to convert HTML to PDF before printing
            
        Returns:
            PrintResult with success status and details
        """
        if config is None:
            config = PrintConfiguration()
        
        # Determine target printer
        target_printer = self.get_configured_printer()
        if config.printer_name:
            # Look for specifically requested printer
            for printer in self.available_printers:
                if printer.name == config.printer_name:
                    target_printer = printer
                    break
        
        if not target_printer:
            return PrintResult(
                success=False,
                message="No suitable printer found",
                error_details="No default or configured printer available"
            )
        
        try:
            # Handle HTML conversion if needed
            print_file_path = file_path
            pdf_converted = False
            
            if file_path.suffix.lower() == '.html' and convert_html:
                pdf_path = file_path.with_suffix('.pdf')
                success, pdf_path, message = self.convert_html_to_pdf(file_path, pdf_path, config)
                
                if success:
                    print_file_path = pdf_path
                    pdf_converted = True
                    logger.info(f"HTML converted to PDF: {pdf_path}")
                else:
                    logger.warning(f"HTML to PDF conversion failed: {message}")
                    # Continue with HTML printing
            
            # Print the file
            success, message = self._execute_print(print_file_path, target_printer, config)
            
            return PrintResult(
                success=success,
                message=message,
                printer_used=target_printer.name,
                pdf_path=print_file_path if pdf_converted else None,
                metadata={
                    'original_file': str(file_path),
                    'print_file': str(print_file_path),
                    'pdf_converted': pdf_converted,
                    'printer_status': target_printer.status.value,
                    'print_config': {
                        'orientation': config.orientation.value,
                        'copies': config.copies,
                        'page_size': config.page_size
                    }
                }
            )
            
        except Exception as e:
            return PrintResult(
                success=False,
                message=f"Print operation failed: {e}",
                printer_used=target_printer.name if target_printer else None,
                error_details=str(e)
            )
    
    def _execute_print(self, file_path: Path, printer: PrinterInfo,
                      config: PrintConfiguration) -> Tuple[bool, str]:
        """Execute the actual print command based on the platform."""
        try:
            if self.system == "Windows":
                return self._print_windows(file_path, printer, config)
            elif self.system in ["Linux", "Darwin"]:
                return self._print_unix(file_path, printer, config)
            else:
                return False, f"Printing not supported on {self.system}"
        except Exception as e:
            return False, f"Print execution failed: {e}"
    
    def _print_windows(self, file_path: Path, printer: PrinterInfo,
                      config: PrintConfiguration) -> Tuple[bool, str]:
        """Execute print on Windows."""
        try:
            if file_path.suffix.lower() == '.pdf':
                # Print PDF using Adobe Reader or system default
                cmd = [
                    "powershell", "-NoProfile", "-Command",
                    f'Start-Process -FilePath "{file_path}" -ArgumentList "/t /h" -Wait'
                ]
            else:
                # Print other files using default application
                cmd = [
                    "powershell", "-NoProfile", "-Command",
                    f'Start-Process -FilePath "{file_path}" -Verb Print'
                ]
            
            result = subprocess.run(cmd, capture_output=True, text=True,
                                  timeout=config.timeout_seconds, check=True)
            
            return True, f"File printed successfully to {printer.name}"
            
        except subprocess.CalledProcessError as e:
            return False, f"Windows print command failed: {e}"
        except subprocess.TimeoutExpired:
            return False, "Print command timed out"
        except Exception as e:
            return False, f"Windows print error: {e}"
    
    def _print_unix(self, file_path: Path, printer: PrinterInfo,
                   config: PrintConfiguration) -> Tuple[bool, str]:
        """Execute print on Unix-like systems (Linux/macOS)."""
        try:
            cmd = ['lpr']
            
            # Add printer specification
            cmd.extend(['-P', printer.name])
            
            # Add configuration options
            if config.copies > 1:
                cmd.extend(['-#', str(config.copies)])
            
            if not config.color:
                cmd.extend(['-o', 'ColorModel=Gray'])
            
            if config.duplex:
                cmd.extend(['-o', 'Duplex=DuplexNoTumble'])
            
            # Add the file
            cmd.append(str(file_path))
            
            result = subprocess.run(cmd, capture_output=True, text=True,
                                  timeout=config.timeout_seconds, check=True)
            
            return True, f"File printed successfully to {printer.name}"
            
        except subprocess.CalledProcessError as e:
            return False, f"Unix print command failed: {e}"
        except subprocess.TimeoutExpired:
            return False, "Print command timed out"
        except FileNotFoundError:
            return False, "lpr command not found - CUPS not installed?"
        except Exception as e:
            return False, f"Unix print error: {e}"
    
    def print_html_report(self, html_path: Path, report_name: str = "Report",
                         config: Optional[PrintConfiguration] = None) -> PrintResult:
        """
        Convenience method specifically for printing HTML reports.
        
        Automatically converts to PDF and prints with sensible defaults.
        """
        if config is None:
            config = PrintConfiguration(
                orientation=PrintOrientation.PORTRAIT,
                margins=(0.5, 0.5, 0.5, 0.5),
                page_size="Letter",
                quality="normal"
            )
        
        logger.info(f"Printing HTML report: {report_name}")
        return self.print_file(html_path, config, convert_html=True)
    
    def get_printer_capabilities(self, printer_name: str) -> Dict[str, Any]:
        """Get detailed capabilities of a specific printer."""
        for printer in self.available_printers:
            if printer.name == printer_name:
                return printer.capabilities or {}
        return {}
    
    def test_printer_connection(self, printer_name: str) -> Tuple[bool, str]:
        """Test if a printer is accessible and ready."""
        for printer in self.available_printers:
            if printer.name == printer_name:
                if printer.status == PrinterStatus.READY:
                    return True, f"Printer {printer_name} is ready"
                else:
                    return False, f"Printer {printer_name} status: {printer.status.value}"
        
        return False, f"Printer {printer_name} not found"


# Global instance for easy access
print_manager = GenericPrintManager()


# Convenience functions for handlers
def get_available_printers() -> List[PrinterInfo]:
    """Get list of all available printers."""
    return print_manager.get_available_printers()


def get_default_printer() -> Optional[PrinterInfo]:
    """Get the default printer."""
    return print_manager.get_default_printer()


def print_html_file(html_path: Path, printer_name: Optional[str] = None) -> PrintResult:
    """Simple function to print HTML file with default configuration."""
    config = PrintConfiguration()
    if printer_name:
        config.printer_name = printer_name
    
    return print_manager.print_html_report(html_path, config=config)


def convert_html_to_pdf(html_path: Path, pdf_path: Optional[Path] = None) -> Tuple[bool, Path, str]:
    """Convert HTML to PDF using the best available method."""
    return print_manager.convert_html_to_pdf(html_path, pdf_path)


def test_printing_setup() -> Dict[str, Any]:
    """Test the complete printing setup and return diagnostic information."""
    diagnostics = {
        'system': platform.system(),
        'printers_found': len(print_manager.available_printers),
        'default_printer': print_manager.default_printer.name if print_manager.default_printer else None,
        'pdf_converters_available': [],
        'environment_config': print_manager.config,
        'printers': [
            {
                'name': p.name,
                'display_name': p.display_name,
                'is_default': p.is_default,
                'status': p.status.value
            } for p in print_manager.available_printers
        ]
    }
    
    # Test PDF converters
    if WEASYPRINT_AVAILABLE:
        diagnostics['pdf_converters_available'].append('weasyprint')
    
    # Test Chrome
    try:
        subprocess.run(['chrome', '--version'], capture_output=True, check=True)
        diagnostics['pdf_converters_available'].append('chrome')
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    # Test wkhtmltopdf
    try:
        subprocess.run(['wkhtmltopdf', '--version'], capture_output=True, check=True)
        diagnostics['pdf_converters_available'].append('wkhtmltopdf')
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    return diagnostics


if __name__ == "__main__":
    # Test the print manager
    print("Testing Generic Print Manager...")
    
    diagnostics = test_printing_setup()
    print(f"System: {diagnostics['system']}")
    print(f"Printers found: {diagnostics['printers_found']}")
    print(f"Default printer: {diagnostics['default_printer']}")
    print(f"PDF converters: {diagnostics['pdf_converters_available']}")
    
    print("\nAvailable Printers:")
    for printer in diagnostics['printers']:
        marker = " (DEFAULT)" if printer['is_default'] else ""
        print(f"  - {printer['name']} [{printer['status']}]{marker}")