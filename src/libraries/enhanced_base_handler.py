#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Enhanced Base Handler

Provides common functionality for all handlers:
- Archive structure creation
- Email delivery
- Processing summaries
- Error handling
- Standardized workflow

This base class implements the enhanced processing pattern:
📥 File Detection → 🎨 Report Generation → 📧 Email Delivery → 📁 Archive Organization → ✅ Success
"""

import json
import shutil
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime
from loguru import logger

from libraries.standardized_handler_interface import ProcessingResult, ProcessingStatus

# Import email notifier and configuration
import sys
current_dir = Path(__file__).parent
src_path = current_dir.parent / "src" / "libraries" 
sys.path.insert(0, str(src_path))

from email_notifier import EmailNotifier
from config import get_config


class EnhancedBaseHandler(ABC):
    """
    Enhanced base handler providing common functionality for all handlers.
    
    Features:
    - Organized archive structure creation
    - Email delivery integration
    - Processing summaries
    - Error handling
    - Standardized workflow
    """
    
    def __init__(self, handler_name: str, archive_directory: str, filename_patterns: List[str]):
        """
        Initialize the enhanced base handler.
        
        Args:
            handler_name: Name of this handler (for logging)
            archive_directory: Directory name for archives
            filename_patterns: List of filename patterns this handler matches
        """
        self.handler_name = handler_name
        self.archive_directory = archive_directory
        self.filename_patterns = filename_patterns
        
        # Initialize email notifier
        self.email_notifier = EmailNotifier()
        
    # ==== GENERIC ARCHIVE MANAGEMENT ====
    
    def create_archive_structure(self, base_name: str = None) -> Dict[str, Path]:
        """
        Create organized archive structure with timestamped folders.
        
        Args:
            base_name: Optional base name for the archive (defaults to processing_timestamp)
            
        Returns:
            Dictionary with paths to created directories
        """
        logger.debug("Creating organized archive structure")
        
        # Get configurable archive base directory
        config = get_config()
        archive_base = config['archive_base_dir']
        
        # Create main archive directory in the configured base location
        archive_root = archive_base / self.archive_directory
        archive_root.mkdir(parents=True, exist_ok=True)
        
        # Create dated subdirectory for this processing session
        process_date = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        archive_name = base_name or f"processing_{process_date}"
        archive_dir = archive_root / archive_name
        archive_dir.mkdir(exist_ok=True)
        
        # Create standardized subdirectories
        subdirs = {
            'archive_root': archive_root,
            'archive_dir': archive_dir,
            'original_dir': archive_dir / "01_original_data",
            'processed_dir': archive_dir / "02_processed_data", 
            'reports_dir': archive_dir / "03_reports",
            'logs_dir': archive_dir / "04_logs"
        }
        
        # Create all subdirectories
        for dir_path in subdirs.values():
            if dir_path != archive_root:  # Don't recreate root
                dir_path.mkdir(exist_ok=True)
        
        logger.info(f"Archive structure created in: {archive_dir}")
        logger.info(f"Archive base directory: {archive_base}")
        return subdirs
    
    def archive_original_file(self, file_path: Path, original_dir: Path) -> Path:
        """
        Archive the original file safely.
        
        Args:
            file_path: Path to original file
            original_dir: Directory to archive to
            
        Returns:
            Path to archived file
        """
        logger.debug("Archiving original file")
        original_archive_path = original_dir / file_path.name
        shutil.copy2(file_path, original_archive_path)
        logger.info(f"Original file archived: {original_archive_path}")
        return original_archive_path
    
    # ==== GENERIC EMAIL DELIVERY ====
    
    def send_report_email(self, report_path: Path, report_title: str, 
                         additional_context: str = None) -> bool:
        """
        Send report via email with standardized formatting.
        
        Args:
            report_path: Path to the report file
            report_title: Title for the email subject
            additional_context: Optional additional context for email
            
        Returns:
            True if email sent successfully
        """
        logger.debug("Attempting email delivery")
        
        try:
            # Check if email is configured
            email_configured = bool(
                (self.email_notifier.sender_email and self.email_notifier.sender_password) or 
                self.email_notifier.gmail_credentials_path
            )
            
            if not email_configured:
                logger.info("📧 Email not configured - skipping email delivery")
                logger.info("💡 To enable email delivery, configure environment variables in .env file")
                return False
            
            # Determine email method based on file type
            if report_path.suffix.lower() == '.html' and 'revenue' in self.handler_name.lower():
                # Use the specific revenue report method for ATM HTML reports
                success = self.email_notifier.send_revenue_report(
                    str(report_path),
                    report_title
                )
            else:
                # Use generic report method for other file types
                success = self.email_notifier.send_generic_report(
                    str(report_path),
                    report_title,
                    report_type=self.handler_name
                )
            
            if success:
                logger.info("✅ Report emailed successfully")
            else:
                logger.warning("⚠️ Email delivery failed - report saved locally")
                
            return success
            
        except Exception as email_error:
            logger.error(f"Email delivery error: {email_error}")
            logger.info("💡 Check .env.template for email configuration instructions")
            return False
    
    # ==== GENERIC PROCESSING SUMMARY ====
    
    def create_processing_summary(self, archive_dir: Path, file_path: Path, 
                                files_created: Dict[str, Path], 
                                data_summary: Dict[str, Any],
                                email_success: bool = False,
                                additional_info: Dict[str, Any] = None) -> Path:
        """
        Create standardized processing summary.
        
        Args:
            archive_dir: Archive directory path
            file_path: Original file path
            files_created: Dictionary of created files
            data_summary: Summary of processed data
            email_success: Whether email delivery succeeded
            additional_info: Any additional information to include
            
        Returns:
            Path to created summary file
        """
        logger.debug("Creating processing summary")
        
        summary_path = archive_dir / "processing_summary.json"
        
        # Check email configuration status
        email_configured = bool(
            (self.email_notifier.sender_email and self.email_notifier.sender_password) or 
            self.email_notifier.gmail_credentials_path
        )
        
        summary = {
            "handler_name": self.handler_name,
            "processing_date": datetime.now().isoformat(),
            "original_file": str(file_path),
            "archive_location": str(archive_dir),
            "files_created": {k: str(v) for k, v in files_created.items()},
            "data_summary": data_summary,
            "email_delivery": {
                "configured": email_configured,
                "attempted": email_configured,
                "successful": email_success,
                "timestamp": datetime.now().isoformat() if email_success else None,
                "note": "Email not configured - see .env.template" if not email_configured else None
            }
        }
        
        # Add any additional information
        if additional_info:
            summary.update(additional_info)
        
        with open(summary_path, 'w') as f:
            json.dump(summary, f, indent=2)
        
        logger.info(f"Processing summary saved: {summary_path}")
        return summary_path
    
    # ==== GENERIC ERROR HANDLING ====
    
    def create_error_result(self, file_path: Path, error_message: str, 
                          error_details: str = None) -> ProcessingResult:
        """
        Create standardized error result.
        
        Args:
            file_path: Path to file that failed processing
            error_message: Main error message
            error_details: Detailed error information
            
        Returns:
            ProcessingResult with failure status
        """
        logger.error(f"Handler {self.handler_name} failed: {error_message}")
        if error_details:
            logger.error(f"Error details: {error_details}")
            
        return ProcessingResult(
            status=ProcessingStatus.FAILURE,
            file_path=file_path,
            message=f"{self.handler_name}: {error_message}",
            error_details=error_details
        )
    
    def create_success_result(self, file_path: Path, archive_dir: Path, 
                            email_success: bool = False, 
                            additional_message: str = None) -> ProcessingResult:
        """
        Create standardized success result.
        
        Args:
            file_path: Path to processed file
            archive_dir: Archive directory
            email_success: Whether email was sent successfully
            additional_message: Optional additional message
            
        Returns:
            ProcessingResult with success status
        """
        base_message = f"{self.handler_name} processing completed successfully!"
        
        if additional_message:
            base_message += f" {additional_message}"
            
        if email_success:
            base_message += f"\n📧 Report emailed and archived in: {archive_dir}"
        else:
            base_message += f"\n📁 Report saved locally in: {archive_dir}"
        
        logger.info(f"✅ {self.handler_name} processing successful")
        logger.info(f"📊 Full processing session archived: {archive_dir}")
        
        return ProcessingResult(
            status=ProcessingStatus.SUCCESS,
            file_path=file_path,
            message=base_message,
            data_processed=True
        )
    
    # ==== ABSTRACT METHODS FOR SUBCLASSES ====
    
    @abstractmethod
    def process_file_specific_logic(self, file_path: Path, archive_dirs: Dict[str, Path]) -> Dict[str, Any]:
        """
        Implement file-specific processing logic.
        
        Args:
            file_path: Path to file to process
            archive_dirs: Dictionary of archive directories
            
        Returns:
            Dictionary with processing results including:
            - processed_data: The processed data
            - report_path: Path to generated report
            - data_summary: Summary of processed data
            - files_created: Dictionary of created files
            
        Should raise exception on failure.
        """
        pass
    
    # ==== STANDARDIZED WORKFLOW ====
    
    def data_handler_process(self, file_path: Path) -> ProcessingResult:
        """
        Standardized processing workflow for all handlers.
        
        📥 File Detection → 🎨 Report Generation → 📧 Email Delivery → 📁 Archive Organization → ✅ Success
        
        Args:
            file_path: Path to file to process
            
        Returns:
            ProcessingResult with status and details
        """
        logger.info(f"Processing with {self.handler_name}: {file_path}")
        
        try:
            # Step 1: Create organized archive structure
            archive_dirs = self.create_archive_structure()
            
            # Step 2: Archive original file
            original_archive_path = self.archive_original_file(file_path, archive_dirs['original_dir'])
            
            # Step 3: Process file using handler-specific logic
            logger.debug("Processing file with handler-specific logic")
            processing_results = self.process_file_specific_logic(file_path, archive_dirs)
            
            # Step 4: Email delivery (if report generated)
            email_success = False
            if 'report_path' in processing_results:
                email_success = self.send_report_email(
                    processing_results['report_path'],
                    f"{self.handler_name} Report - {datetime.now().strftime('%B %Y')}"
                )
            
            # Step 5: Create processing summary
            files_created = processing_results.get('files_created', {})
            files_created['original_archive'] = original_archive_path
            
            self.create_processing_summary(
                archive_dirs['archive_dir'],
                file_path,
                files_created,
                processing_results.get('data_summary', {}),
                email_success,
                processing_results.get('additional_info', {})
            )
            
            # Step 6: Return success result
            return self.create_success_result(
                file_path,
                archive_dirs['archive_dir'],
                email_success,
                processing_results.get('success_message')
            )
            
        except Exception as e:
            return self.create_error_result(
                file_path,
                f"Processing failed",
                str(e)
            )
    
    # ==== STANDARD INTERFACE METHODS ====
    
    def can_handle_file(self, file_path: Path) -> bool:
        """Check if this handler can process the given file."""
        filename = file_path.name
        return any(pattern in filename for pattern in self.filename_patterns)
    
    def get_confidence_score(self, file_path: Path) -> float:
        """Get confidence score - subclasses should override for specific scoring."""
        if not self.can_handle_file(file_path):
            return 0.0
        return 50.0  # Default moderate confidence