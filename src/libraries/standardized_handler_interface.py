#!/usr/bin/env python
"""
Standardized Handler Interface for AutomateTheRepetitive Framework

This module defines the standard interface all handlers should implement,
including proper return value handling and print request support.

Updated to support the new print request system where handlers return
print jobs instead of executing prints directly.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Dict, Any
from enum import Enum
from abc import ABC, abstractmethod

# Import print request system
try:
    from libraries.print_service import PrintRequest, PrintFormat, PrintPriority
except ImportError:
    # Fallback if print_service not available
    PrintRequest = None
    PrintFormat = None
    PrintPriority = None

class ProcessingStatus(Enum):
    """Standard processing status codes."""
    SUCCESS = "success"
    FAILURE = "failure"
    PARTIAL = "partial"
    SKIPPED = "skipped"
    ERROR = "error"

class ArchiveAction(Enum):
    """Archive actions that can be performed."""
    MOVED = "moved"
    COPIED = "copied"
    SKIPPED = "skipped"
    FAILED = "failed"

@dataclass
class ArchiveResult:
    """Result of file archival operation."""
    action: ArchiveAction
    source_path: Optional[Path] = None
    destination_path: Optional[Path] = None
    error_message: Optional[str] = None
    
    @property
    def success(self) -> bool:
        """Check if archive operation was successful."""
        return self.action in [ArchiveAction.MOVED, ArchiveAction.COPIED]

@dataclass
class ProcessingResult:
    """
    Standardized result object that all handlers should return.
    
    This provides consistent interface for the main processing framework
    and includes support for print requests instead of direct printing.
    """
    status: ProcessingStatus
    file_path: Path
    message: str = ""
    data_processed: bool = False
    archive_result: Optional[ArchiveResult] = None
    print_requests: List = field(default_factory=list)  # List[PrintRequest] when available
    metadata: Dict[str, Any] = field(default_factory=dict)
    error_details: Optional[str] = None
    
    @property
    def success(self) -> bool:
        """Check if processing was successful."""
        return self.status == ProcessingStatus.SUCCESS
    
    @property
    def has_print_requests(self) -> bool:
        """Check if this result contains print requests."""
        return len(self.print_requests) > 0
    
    def add_print_request(self, file_path: Path, 
                         format: Optional['PrintFormat'] = None,
                         priority: Optional['PrintPriority'] = None,
                         copies: int = 1,
                         title: Optional[str] = None):
        """
        Add a print request to this processing result.
        
        Args:
            file_path: Path to file to print
            format: Print format (auto-detected if None)
            priority: Print priority (normal if None)
            copies: Number of copies to print
            title: Title for the print job
        """
        if PrintRequest is None:
            # Print service not available, fall back to metadata
            self.metadata.setdefault('legacy_print_files', []).append(str(file_path))
            return
        
        # Use defaults if not specified
        if format is None:
            format = PrintFormat.AUTO
        if priority is None:
            priority = PrintPriority.NORMAL
            
        request = PrintRequest(
            file_path=file_path,
            format=format,
            priority=priority,
            copies=copies,
            title=title or f"Output from {self.file_path.name}"
        )
        
        self.print_requests.append(request)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary for logging/serialization."""
        return {
            'status': self.status.value,
            'file_path': str(self.file_path),
            'message': self.message,
            'data_processed': self.data_processed,
            'archive_result': {
                'action': self.archive_result.action.value,
                'source_path': str(self.archive_result.source_path) if self.archive_result.source_path else None,
                'destination_path': str(self.archive_result.destination_path) if self.archive_result.destination_path else None,
                'error_message': self.archive_result.error_message
            } if self.archive_result else None,
            'print_requests_count': len(self.print_requests),
            'metadata': self.metadata,
            'error_details': self.error_details,
            'success': self.success,
            'has_print_requests': self.has_print_requests
        }

class BaseHandler(ABC):
    """
    Abstract base class for all file handlers.
    
    All handlers should inherit from this class and implement
    the data_handler_process method.
    """
    
    def __init__(self, name: str):
        self.name = name
        self.supported_extensions: List[str] = []
        self.archive_directory: Optional[Path] = None
        
    @abstractmethod
    def data_handler_process(self, file_path: Path) -> ProcessingResult:
        """
        Process a file and return standardized result.
        
        Args:
            file_path: Path to file to process
            
        Returns:
            ProcessingResult with status, messages, and print requests
        """
        pass
    
    def can_handle(self, file_path: Path) -> bool:
        """
        Check if this handler can process the given file.
        
        Args:
            file_path: Path to check
            
        Returns:
            True if handler can process this file
        """
        if not self.supported_extensions:
            return True  # Handler accepts all files
            
        return file_path.suffix.lower() in self.supported_extensions
    
    def create_success_result(self, file_path: Path, message: str = "", 
                             data_processed: bool = True) -> ProcessingResult:
        """Create a success result."""
        return ProcessingResult(
            status=ProcessingStatus.SUCCESS,
            file_path=file_path,
            message=message,
            data_processed=data_processed
        )
    
    def create_failure_result(self, file_path: Path, message: str, 
                             error_details: Optional[str] = None) -> ProcessingResult:
        """Create a failure result."""
        return ProcessingResult(
            status=ProcessingStatus.FAILURE,
            file_path=file_path,
            message=message,
            error_details=error_details
        )
    
    def create_archive_result(self, action: ArchiveAction, 
                             source_path: Optional[Path] = None,
                             destination_path: Optional[Path] = None,
                             error_message: Optional[str] = None) -> ArchiveResult:
        """Create an archive result."""
        return ArchiveResult(
            action=action,
            source_path=source_path,
            destination_path=destination_path,
            error_message=error_message
        )

def create_standard_success_result(file_path: Path, message: str = "Processing completed successfully") -> ProcessingResult:
    """
    Convenience function to create a standard success result.
    
    Args:
        file_path: Path that was processed
        message: Success message
        
    Returns:
        ProcessingResult indicating success
    """
    return ProcessingResult(
        status=ProcessingStatus.SUCCESS,
        file_path=file_path,
        message=message,
        data_processed=True
    )

def create_standard_failure_result(file_path: Path, error_message: str, 
                                  error_details: Optional[str] = None) -> ProcessingResult:
    """
    Convenience function to create a standard failure result.
    
    Args:
        file_path: Path that failed to process
        error_message: Error message
        error_details: Optional detailed error information
        
    Returns:
        ProcessingResult indicating failure
    """
    return ProcessingResult(
        status=ProcessingStatus.FAILURE,
        file_path=file_path,
        message=error_message,
        error_details=error_details
    )

# Legacy support functions for existing handlers
def return_success(file_path: Path, message: str = "Processing completed") -> bool:
    """
    Legacy function for handlers that still return boolean.
    
    DEPRECATED: Use ProcessingResult instead.
    """
    return True

def return_failure(file_path: Path, message: str = "Processing failed") -> bool:
    """
    Legacy function for handlers that still return boolean.
    
    DEPRECATED: Use ProcessingResult instead.
    """
    return False

if __name__ == "__main__":
    # Example usage of the standardized interface
    print("Standardized Handler Interface Example")
    print("=" * 45)
    
    # Example processing result
    test_file = Path("test_input.csv")
    
    # Success case
    result = create_standard_success_result(test_file, "CSV processed successfully")
    
    # Add print request for output
    if PrintFormat:  # Only if print service available
        result.add_print_request(
            Path("output_report.xlsx"), 
            format=PrintFormat.EXCEL,
            priority=PrintPriority.HIGH,
            title="Monthly Transaction Report"
        )
    
    # Add archive information
    result.archive_result = ArchiveResult(
        action=ArchiveAction.MOVED,
        source_path=test_file,
        destination_path=Path("archive/test_input_processed.csv")
    )
    
    # Display result
    print(f"Processing result: {result.status.value}")
    print(f"Success: {result.success}")
    print(f"Has print requests: {result.has_print_requests}")
    print(f"Archive success: {result.archive_result.success if result.archive_result else 'N/A'}")
    
    # Convert to dict for logging
    print("\nResult as dict:")
    import json
    print(json.dumps(result.to_dict(), indent=2))