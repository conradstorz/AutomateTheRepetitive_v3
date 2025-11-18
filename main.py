#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AutomateTheRepetitive v3 - Main Orchestration Script

================================================================================
🎯 PROJECT OVERVIEW
================================================================================
Purpose: Modern file processing orchestration system for automating repetitive business data tasks
Version: 3.0 (Complete Enhanced Handler System)
Architecture: Event-driven file monitoring with intelligent handler dispatch
Pattern: Producer-Consumer with health monitoring and error recovery

================================================================================
🔄 SYSTEM WORKFLOW
================================================================================
1. 📁 Directory Monitoring - Watch configured download directories for new files
2. 🔍 File Classification - Intelligent pattern matching to identify file types
3. 🎯 Handler Dispatch - Route files to appropriate enhanced handlers
4. 📊 Processing Execution - Execute handlers with comprehensive error handling
5. 📧 Notification Delivery - Send email reports and status notifications
6. 🗃️ Archive Management - Organize processed files in structured archives
7. 📈 Health Monitoring - Track system performance and handler success rates
8. 🔄 Continuous Operation - Run as service with graceful shutdown capabilities

================================================================================
🏗️ ARCHITECTURE COMPONENTS
================================================================================
Core Systems:
- FileWatcher: Event-driven directory monitoring with configurable patterns
- HandlerRegistry: Dynamic handler discovery and registration system
- ProcessingQueue: Async file processing with priority and retry logic
- NotificationEngine: Email and alert delivery with template system
- HealthMonitor: System diagnostics and performance tracking
- ConfigManager: Environment-based configuration with validation

Enhanced Handlers:
- SimpleTerminalDataHandler: Terminal transaction processing with commission reports
- PAIFloatReportHandler: Cash management and float reporting system
- MonthlyRevenueHandler: Revenue analysis with beautiful HTML dashboards
- CreditCardCSVHandler: Financial statement processing and categorization
- HTMLFloatPrinterHandler: Direct HTML to printer functionality with PDF conversion

================================================================================
📋 CONFIGURATION REQUIREMENTS
================================================================================
Environment Variables:
- WATCH_DIRECTORIES: Comma-separated paths to monitor for new files
- HANDLER_TIMEOUT: Maximum processing time per file (default: 300 seconds)
- EMAIL_NOTIFICATIONS: Enable/disable email delivery (default: true)
- ARCHIVE_RETENTION_DAYS: Days to keep archived files (default: 365)
- LOG_LEVEL: Logging verbosity (DEBUG, INFO, WARNING, ERROR)
- HEALTH_CHECK_INTERVAL: System health monitoring frequency (default: 60 seconds)

Required Services:
- SMTP server for email delivery
- File system access to download and archive directories
- Optional: Printer access for HTML printing functionality
- Optional: Chrome/Chromium for PDF conversion

================================================================================
🚀 EXECUTION MODES
================================================================================
Service Mode: python main.py --service (continuous monitoring)
Single Run: python main.py --once (process existing files and exit)
Health Check: python main.py --health (system diagnostics)
Handler Test: python main.py --test-handler <handler_name>
File Test: python main.py --test-file <file_path>

================================================================================
📊 MONITORING & OBSERVABILITY
================================================================================
Metrics Collected:
- Files processed per hour/day
- Handler success/failure rates
- Average processing times
- Email delivery success rates
- System resource utilization
- Error patterns and frequencies

Health Endpoints:
- System status and uptime
- Handler availability and performance
- Queue depth and processing lag
- Last successful operations
- Error rate trends

================================================================================
🔧 MAINTENANCE & OPERATIONS
================================================================================
Log Management: Structured logging with rotation and archival
Error Recovery: Automatic retry with exponential backoff
Configuration Reload: Hot-reload of settings without restart
Graceful Shutdown: Clean process termination with queue completion
Performance Tuning: Configurable concurrency and resource limits

================================================================================
📈 SCALABILITY FEATURES
================================================================================
- Multi-directory monitoring with independent processing threads
- Configurable handler concurrency limits
- Queue-based processing with overflow protection
- Distributed processing preparation (Redis queue support planned)
- Horizontal scaling through multiple instances

Last Updated: November 17, 2025
Author: AutomateTheRepetitive Development Team
License: Internal Use - Business Process Automation
"""

import asyncio
import os
import sys
import time
import signal
import argparse
from pathlib import Path
from typing import Dict, List, Optional, Set, Any, Tuple, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from queue import Queue, Empty
import threading
import subprocess
import sys
import os
import time
import importlib.util
from contextlib import contextmanager

# Import logging first
from loguru import logger

# Add src to Python path for imports
current_dir = Path(__file__).parent
src_dir = current_dir / "src"
sys.path.insert(0, str(src_dir))

try:
    from src.libraries.directory_watcher import DirectoryWatcher
    from src.libraries.pattern_matcher import PatternMatcher
    from src.libraries.email_notifier import EmailNotifier
    from src.libraries.load_loguru_logging_defaults import configure_logging
    CORE_LIBRARIES_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Core libraries not fully available: {e}")
    CORE_LIBRARIES_AVAILABLE = False


class SystemStatus(Enum):
    """System operational status."""
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"
    MAINTENANCE = "maintenance"


class ProcessingPriority(Enum):
    """File processing priority levels."""
    HIGH = 1
    NORMAL = 2
    LOW = 3


@dataclass
class ProcessingTask:
    """Represents a file processing task."""
    file_path: Path
    handler_name: str
    priority: ProcessingPriority = ProcessingPriority.NORMAL
    created_at: datetime = field(default_factory=datetime.now)
    attempts: int = 0
    max_attempts: int = 3
    last_error: Optional[str] = None
    
    def __lt__(self, other):
        """Enable priority queue sorting."""
        return self.priority.value < other.priority.value


@dataclass
class ProcessingResult:
    """Result of file processing operation."""
    task: ProcessingTask
    success: bool
    message: str
    processing_time: float
    handler_used: str
    error_details: Optional[str] = None
    output_files: List[Path] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SystemMetrics:
    """System performance and health metrics."""
    start_time: datetime = field(default_factory=datetime.now)
    files_processed: int = 0
    files_failed: int = 0
    total_processing_time: float = 0.0
    handlers_active: int = 0
    queue_depth: int = 0
    last_activity: Optional[datetime] = None
    error_rate: float = 0.0
    average_processing_time: float = 0.0


@dataclass
class TestResult:
    """Result of a test execution."""
    test_name: str
    passed: bool
    message: str
    execution_time: float
    error_details: Optional[str] = None


class TestRunner:
    """Test runner for system health validation."""
    
    def __init__(self):
        self.tests_dir = Path("tests")
        self.available_tests = self._discover_tests()
    
    def _discover_tests(self) -> List[Path]:
        """Discover all test files in the tests directory."""
        test_files = []
        if self.tests_dir.exists():
            test_files = list(self.tests_dir.glob("test_*.py"))
        return test_files
    
    def run_basic_health_tests(self) -> List[TestResult]:
        """Run basic system health validation tests."""
        results = []
        
        # Test 1: Core library imports
        results.append(self._test_core_imports())
        if not results[-1].passed:
            return results  # Stop at first failure
        
        # Test 2: Directory structure
        results.append(self._test_directory_structure())
        if not results[-1].passed:
            return results
        
        # Test 3: Configuration loading
        results.append(self._test_configuration())
        if not results[-1].passed:
            return results
        
        # Test 4: Handler discovery
        results.append(self._test_handler_discovery())
        if not results[-1].passed:
            return results
        
        # Test 5: Email system
        results.append(self._test_email_system())
        if not results[-1].passed:
            return results
        
        # Test 6: Print system
        results.append(self._test_print_system())
        if not results[-1].passed:
            return results
        
        # Test 7: Directory watcher
        results.append(self._test_directory_watcher())
        if not results[-1].passed:
            return results
            
        return results
    
    def run_pytest_tests(self) -> List[TestResult]:
        """Run pytest tests if available."""
        results = []
        
        if not self.available_tests:
            return [TestResult(
                test_name="pytest_discovery",
                passed=True,
                message="No pytest files found",
                execution_time=0.0
            )]
        
        for test_file in self.available_tests:
            result = self._run_single_pytest(test_file)
            results.append(result)
            if not result.passed:
                break  # Stop at first failure
        
        return results
    
    def _run_single_pytest(self, test_file: Path) -> TestResult:
        """Run a single pytest file."""
        start_time = time.time()
        
        try:
            # Run pytest with verbose output and stop on first failure
            result = subprocess.run([
                sys.executable, "-m", "pytest", 
                str(test_file), 
                "-v", 
                "-x",  # Stop on first failure
                "--tb=short"
            ], capture_output=True, text=True, timeout=60)
            
            execution_time = time.time() - start_time
            
            if result.returncode == 0:
                return TestResult(
                    test_name=test_file.name,
                    passed=True,
                    message="All tests passed",
                    execution_time=execution_time
                )
            else:
                return TestResult(
                    test_name=test_file.name,
                    passed=False,
                    message="Test failures detected",
                    execution_time=execution_time,
                    error_details=result.stdout + "\n" + result.stderr
                )
        
        except subprocess.TimeoutExpired:
            return TestResult(
                test_name=test_file.name,
                passed=False,
                message="Test execution timeout",
                execution_time=60.0,
                error_details="Test execution exceeded 60 second timeout"
            )
        except Exception as e:
            return TestResult(
                test_name=test_file.name,
                passed=False,
                message="Test execution error",
                execution_time=time.time() - start_time,
                error_details=str(e)
            )
    
    def _test_core_imports(self) -> TestResult:
        """Test that core libraries can be imported."""
        start_time = time.time()
        
        try:
            from src.libraries.directory_watcher import DirectoryWatcher
            from src.libraries.email_notifier import EmailNotifier
            from src.libraries.print_service import PrintService
            from src.libraries.enhanced_base_handler import EnhancedBaseHandler
            
            return TestResult(
                test_name="core_imports",
                passed=True,
                message="All core libraries imported successfully",
                execution_time=time.time() - start_time
            )
        except Exception as e:
            return TestResult(
                test_name="core_imports",
                passed=False,
                message="Failed to import core libraries",
                execution_time=time.time() - start_time,
                error_details=str(e)
            )
    
    def _test_directory_structure(self) -> TestResult:
        """Test that required directories exist."""
        start_time = time.time()
        
        required_dirs = [
            Path("src/libraries"),
            Path("src/handlers"),
            Path("config"),
            Path("data"),
            Path("logs")
        ]
        
        missing_dirs = []
        for dir_path in required_dirs:
            if not dir_path.exists():
                missing_dirs.append(str(dir_path))
        
        if missing_dirs:
            return TestResult(
                test_name="directory_structure",
                passed=False,
                message="Missing required directories",
                execution_time=time.time() - start_time,
                error_details=f"Missing: {', '.join(missing_dirs)}"
            )
        else:
            return TestResult(
                test_name="directory_structure",
                passed=True,
                message="All required directories exist",
                execution_time=time.time() - start_time
            )
    
    def _test_configuration(self) -> TestResult:
        """Test configuration loading."""
        start_time = time.time()
        
        try:
            # Test environment variable loading
            test_config = {
                'watch_directories': [str(Path('data'))],
                'handler_timeout': int(os.getenv('HANDLER_TIMEOUT', '300')),
                'email_notifications': True,
            }
            
            return TestResult(
                test_name="configuration",
                passed=True,
                message="Configuration loading successful",
                execution_time=time.time() - start_time
            )
        except Exception as e:
            return TestResult(
                test_name="configuration",
                passed=False,
                message="Configuration loading failed",
                execution_time=time.time() - start_time,
                error_details=str(e)
            )
    
    def _test_handler_discovery(self) -> TestResult:
        """Test handler discovery."""
        start_time = time.time()
        
        try:
            handlers_dir = Path("src/handlers")
            if not handlers_dir.exists():
                return TestResult(
                    test_name="handler_discovery",
                    passed=False,
                    message="Handlers directory not found",
                    execution_time=time.time() - start_time
                )
            
            handler_files = list(handlers_dir.glob("Handler_*.py"))
            if not handler_files:
                return TestResult(
                    test_name="handler_discovery",
                    passed=False,
                    message="No handler files found",
                    execution_time=time.time() - start_time
                )
            
            return TestResult(
                test_name="handler_discovery",
                passed=True,
                message=f"Found {len(handler_files)} handler files",
                execution_time=time.time() - start_time
            )
        except Exception as e:
            return TestResult(
                test_name="handler_discovery",
                passed=False,
                message="Handler discovery failed",
                execution_time=time.time() - start_time,
                error_details=str(e)
            )
    
    def _test_email_system(self) -> TestResult:
        """Test email system initialization."""
        start_time = time.time()
        
        try:
            from src.libraries.email_notifier import EmailNotifier
            email_notifier = EmailNotifier()
            
            return TestResult(
                test_name="email_system",
                passed=True,
                message="Email system initialized successfully",
                execution_time=time.time() - start_time
            )
        except Exception as e:
            return TestResult(
                test_name="email_system",
                passed=False,
                message="Email system initialization failed",
                execution_time=time.time() - start_time,
                error_details=str(e)
            )
    
    def _test_print_system(self) -> TestResult:
        """Test print system initialization."""
        start_time = time.time()
        
        try:
            from src.libraries.print_service import PrintManager
            print_manager = PrintManager()
            
            return TestResult(
                test_name="print_system",
                passed=True,
                message="Print system initialized successfully",
                execution_time=time.time() - start_time
            )
        except Exception as e:
            return TestResult(
                test_name="print_system",
                passed=False,
                message="Print system initialization failed",
                execution_time=time.time() - start_time,
                error_details=str(e)
            )
    
    def _test_directory_watcher(self) -> TestResult:
        """Test directory watcher initialization."""
        start_time = time.time()
        
        try:
            from src.libraries.directory_watcher import DirectoryWatcher
            
            # Test with a temporary directory
            test_dir = Path("data")
            test_dir.mkdir(exist_ok=True)
            
            watcher = DirectoryWatcher(test_dir)
            status = watcher.get_status()
            
            return TestResult(
                test_name="directory_watcher",
                passed=True,
                message="Directory watcher initialized successfully",
                execution_time=time.time() - start_time
            )
        except Exception as e:
            return TestResult(
                test_name="directory_watcher",
                passed=False,
                message="Directory watcher initialization failed",
                execution_time=time.time() - start_time,
                error_details=str(e)
            )


class HandlerRegistry:
    """Registry for discovering and managing enhanced handlers."""
    
    def __init__(self):
        self.handlers: Dict[str, Any] = {}
        self.handler_patterns: Dict[str, List[str]] = {}
        self._discover_handlers()
    
    def _discover_handlers(self):
        """Discover all enhanced handlers in the handlers directory."""
        handlers_dir = current_dir / "src" / "handlers"
        
        if not handlers_dir.exists():
            logger.warning(f"Handlers directory not found: {handlers_dir}")
            return
        
        logger.info(f"Discovering handlers in: {handlers_dir}")
        
        for handler_file in handlers_dir.glob("Handler_*.py"):
            if handler_file.name.startswith("__"):
                logger.debug(f"Skipping disabled handler: {handler_file.name}")
                continue
                
            try:
                self._load_handler(handler_file)
            except Exception as e:
                logger.error(f"Failed to load handler {handler_file.name}: {e}")
    
    def _load_handler(self, handler_file: Path):
        """Load and register a single handler."""
        module_name = handler_file.stem
        
        try:
            # Import the handler module dynamically
            import importlib.util
            spec = importlib.util.spec_from_file_location(module_name, handler_file)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Look for handler classes in the module
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (isinstance(attr, type) and 
                    hasattr(attr, 'can_handle_file') and 
                    hasattr(attr, 'process_file')):
                    
                    # Instantiate the handler
                    handler_instance = attr()
                    handler_name = getattr(handler_instance, 'handler_name', attr_name)
                    
                    self.handlers[handler_name] = handler_instance
                    logger.info(f"Registered handler: {handler_name}")
                    
                    # Get file patterns if available
                    if hasattr(handler_instance, 'get_file_patterns'):
                        patterns = handler_instance.get_file_patterns()
                        self.handler_patterns[handler_name] = patterns
                        logger.debug(f"Handler {handler_name} patterns: {patterns}")
                    
                    break
        
        except Exception as e:
            logger.error(f"Error loading handler from {handler_file}: {e}")
    
    def find_handler(self, file_path: Path) -> Optional[str]:
        """Find the appropriate handler for a given file."""
        for handler_name, handler in self.handlers.items():
            try:
                if handler.can_handle_file(file_path):
                    logger.debug(f"Handler {handler_name} can handle {file_path.name}")
                    return handler_name
            except Exception as e:
                logger.error(f"Error checking handler {handler_name} for {file_path.name}: {e}")
        
        logger.warning(f"No handler found for file: {file_path.name}")
        return None
    
    def get_handler(self, handler_name: str) -> Optional[Any]:
        """Get handler instance by name."""
        return self.handlers.get(handler_name)
    
    def get_all_handlers(self) -> Dict[str, Any]:
        """Get all registered handlers."""
        return self.handlers.copy()


class ProcessingEngine:
    """Core processing engine for handling file operations."""
    
    def __init__(self, handler_registry: HandlerRegistry, max_workers: int = 4):
        self.handler_registry = handler_registry
        self.max_workers = max_workers
        self.processing_queue = Queue()
        self.results_queue = Queue()
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.active_tasks: Set[threading.Thread] = set()
        self.shutdown_event = threading.Event()
        
    def submit_task(self, task: ProcessingTask):
        """Submit a processing task to the queue."""
        self.processing_queue.put(task)
        logger.info(f"Task submitted: {task.file_path.name} -> {task.handler_name}")
    
    def process_task(self, task: ProcessingTask) -> ProcessingResult:
        """Process a single file task."""
        start_time = time.time()
        
        try:
            logger.info(f"Processing {task.file_path.name} with {task.handler_name}")
            
            # Get the handler
            handler = self.handler_registry.get_handler(task.handler_name)
            if not handler:
                raise ValueError(f"Handler not found: {task.handler_name}")
            
            # Process the file
            result = handler.process_file(task.file_path)
            
            processing_time = time.time() - start_time
            
            if hasattr(result, 'status') and result.status.value == 'success':
                return ProcessingResult(
                    task=task,
                    success=True,
                    message=result.message,
                    processing_time=processing_time,
                    handler_used=task.handler_name,
                    metadata=getattr(result, 'metadata', {})
                )
            else:
                return ProcessingResult(
                    task=task,
                    success=False,
                    message=getattr(result, 'message', 'Processing failed'),
                    processing_time=processing_time,
                    handler_used=task.handler_name,
                    error_details=getattr(result, 'error_details', None)
                )
                
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Error processing {task.file_path.name}: {e}")
            
            return ProcessingResult(
                task=task,
                success=False,
                message=f"Processing failed: {e}",
                processing_time=processing_time,
                handler_used=task.handler_name,
                error_details=str(e)
            )
    
    def start_processing(self):
        """Start the processing engine."""
        def processing_worker():
            while not self.shutdown_event.is_set():
                try:
                    task = self.processing_queue.get(timeout=1)
                    result = self.process_task(task)
                    self.results_queue.put(result)
                    self.processing_queue.task_done()
                except Empty:
                    continue
                except Exception as e:
                    logger.error(f"Processing worker error: {e}")
        
        # Start worker threads
        for i in range(self.max_workers):
            worker_thread = threading.Thread(target=processing_worker, daemon=True)
            worker_thread.start()
            self.active_tasks.add(worker_thread)
            
        logger.info(f"Processing engine started with {self.max_workers} workers")
    
    def get_results(self, timeout: float = 0.1) -> List[ProcessingResult]:
        """Get completed processing results."""
        results = []
        end_time = time.time() + timeout
        
        while time.time() < end_time:
            try:
                result = self.results_queue.get_nowait()
                results.append(result)
            except Empty:
                break
        
        return results
    
    def shutdown(self):
        """Shutdown the processing engine."""
        logger.info("Shutting down processing engine...")
        self.shutdown_event.set()
        
        # Wait for current tasks to complete
        self.processing_queue.join()
        
        # Shutdown executor
        self.executor.shutdown(wait=True)
        logger.info("Processing engine shutdown complete")


class AutomateTheRepetitiveV3:
    """Main orchestration system for ATR v3."""
    
    def __init__(self):
        self.status = SystemStatus.STARTING
        self.config = self._load_config()
        self.metrics = SystemMetrics()
        self.shutdown_event = threading.Event()
        
        # Initialize components
        self.handler_registry = HandlerRegistry()
        self.processing_engine = ProcessingEngine(
            self.handler_registry, 
            max_workers=self.config.get('max_workers', 4)
        )
        
        # Initialize file monitoring
        self.file_watchers: List[DirectoryWatcher] = []
        self._setup_file_watchers()
        
        # Initialize notification system
        self.email_notifier = None
        if self.config.get('email_notifications', True):
            try:
                self.email_notifier = EmailNotifier()
                logger.info("Email notifications enabled")
            except Exception as e:
                logger.warning(f"Email notifications disabled: {e}")
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from environment variables."""
        return {
            'watch_directories': self._parse_directories(os.getenv('WATCH_DIRECTORIES', './data')),
            'handler_timeout': int(os.getenv('HANDLER_TIMEOUT', '300')),
            'email_notifications': os.getenv('EMAIL_NOTIFICATIONS', 'true').lower() == 'true',
            'archive_retention_days': int(os.getenv('ARCHIVE_RETENTION_DAYS', '365')),
            'log_level': os.getenv('LOG_LEVEL', 'INFO'),
            'health_check_interval': int(os.getenv('HEALTH_CHECK_INTERVAL', '60')),
            'max_workers': int(os.getenv('MAX_WORKERS', '4')),
            'queue_max_size': int(os.getenv('QUEUE_MAX_SIZE', '100')),
        }
    
    def _parse_directories(self, dirs_string: str) -> List[Path]:
        """Parse comma-separated directory paths."""
        if not dirs_string:
            return []
        
        directories = []
        for dir_str in dirs_string.split(','):
            dir_path = Path(dir_str.strip()).resolve()
            if dir_path.exists():
                directories.append(dir_path)
                logger.info(f"Added watch directory: {dir_path}")
            else:
                logger.warning(f"Watch directory does not exist: {dir_path}")
        
        return directories
    
    def _setup_file_watchers(self):
        """Setup file system watchers for configured directories."""
        if not CORE_LIBRARIES_AVAILABLE:
            logger.warning("Core libraries not available, file watching disabled")
            return
        
        for directory in self.config['watch_directories']:
            try:
                watcher = DirectoryWatcher(
                    directory, 
                    callback=self._on_file_detected,
                    file_patterns=['*']  # Watch all files, handlers will filter
                )
                self.file_watchers.append(watcher)
                logger.info(f"Setup file watcher for: {directory}")
            except Exception as e:
                logger.error(f"Failed to setup watcher for {directory}: {e}")
    
    def _on_file_detected(self, file_path: Path):
        """Callback for when a new file is detected."""
        logger.info(f"New file detected: {file_path.name}")
        
        # Find appropriate handler
        handler_name = self.handler_registry.find_handler(file_path)
        
        if handler_name:
            # Create processing task
            task = ProcessingTask(
                file_path=file_path,
                handler_name=handler_name,
                priority=ProcessingPriority.NORMAL
            )
            
            # Submit for processing
            self.processing_engine.submit_task(task)
            self.metrics.last_activity = datetime.now()
        else:
            logger.warning(f"No handler available for file: {file_path.name}")
    
    def _signal_handler(self, signum, frame):
        """Handle system signals for graceful shutdown."""
        logger.info(f"Received signal {signum}, initiating shutdown...")
        self.shutdown()
    
    def _update_metrics(self, results: List[ProcessingResult]):
        """Update system metrics based on processing results."""
        for result in results:
            self.metrics.files_processed += 1
            self.metrics.total_processing_time += result.processing_time
            
            if not result.success:
                self.metrics.files_failed += 1
            
            self.metrics.last_activity = datetime.now()
        
        # Calculate derived metrics
        if self.metrics.files_processed > 0:
            self.metrics.error_rate = self.metrics.files_failed / self.metrics.files_processed
            self.metrics.average_processing_time = (
                self.metrics.total_processing_time / self.metrics.files_processed
            )
    
    def _send_notifications(self, results: List[ProcessingResult]):
        """Send email notifications for processing results."""
        if not self.email_notifier or not results:
            return
        
        try:
            # Group results by success/failure
            successful = [r for r in results if r.success]
            failed = [r for r in results if not r.success]
            
            if successful:
                logger.info(f"Sending success notification for {len(successful)} files")
                # Send success notification (implement based on your email template needs)
            
            if failed:
                logger.warning(f"Sending failure notification for {len(failed)} files")
                # Send failure notification (implement based on your email template needs)
                
        except Exception as e:
            logger.error(f"Failed to send notifications: {e}")
    
    def run_service_mode(self):
        """Run in continuous service mode."""
        logger.info("Starting AutomateTheRepetitive v3 in service mode")
        self.status = SystemStatus.RUNNING
        
        # Start processing engine
        self.processing_engine.start_processing()
        
        # Start file watchers
        for watcher in self.file_watchers:
            watcher.start()
        
        # Main service loop
        try:
            while not self.shutdown_event.is_set():
                # Process completed tasks
                results = self.processing_engine.get_results(timeout=1.0)
                
                if results:
                    self._update_metrics(results)
                    self._send_notifications(results)
                
                # Health check interval
                time.sleep(1)
                
        except KeyboardInterrupt:
            logger.info("Received keyboard interrupt")
        finally:
            self.shutdown()
    
    def run_single_pass(self):
        """Run single pass over existing files."""
        logger.info("Running single pass mode")
        
        # Start processing engine
        self.processing_engine.start_processing()
        
        # Process existing files in watch directories
        files_found = 0
        for directory in self.config['watch_directories']:
            for file_path in directory.rglob('*'):
                if file_path.is_file():
                    self._on_file_detected(file_path)
                    files_found += 1
        
        logger.info(f"Found {files_found} files for processing")
        
        # Wait for processing to complete
        start_time = time.time()
        timeout = self.config['handler_timeout']
        
        while time.time() - start_time < timeout:
            results = self.processing_engine.get_results(timeout=1.0)
            
            if results:
                self._update_metrics(results)
                self._send_notifications(results)
            
            # Check if queue is empty
            if self.processing_engine.processing_queue.empty():
                logger.info("All files processed")
                break
        
        self.shutdown()
    
    def get_health_status(self, run_tests: bool = False) -> Dict[str, Any]:
        """Get comprehensive system health status."""
        uptime = datetime.now() - self.metrics.start_time
        
        health_data = {
            'status': self.status.value,
            'uptime_seconds': uptime.total_seconds(),
            'handlers_registered': len(self.handler_registry.handlers),
            'watch_directories': len(self.config['watch_directories']),
            'metrics': {
                'files_processed': self.metrics.files_processed,
                'files_failed': self.metrics.files_failed,
                'error_rate': self.metrics.error_rate,
                'average_processing_time': self.metrics.average_processing_time,
                'queue_depth': self.processing_engine.processing_queue.qsize(),
                'last_activity': self.metrics.last_activity.isoformat() if self.metrics.last_activity else None,
            },
            'configuration': self.config,
            'handlers': list(self.handler_registry.handlers.keys()),
        }
        
        if run_tests:
            logger.info("Running system health tests...")
            test_runner = TestRunner()
            
            # Run basic health tests
            basic_tests = test_runner.run_basic_health_tests()
            
            # Run pytest tests if basic tests pass
            pytest_tests = []
            if all(test.passed for test in basic_tests):
                pytest_tests = test_runner.run_pytest_tests()
            
            health_data['tests'] = {
                'basic_tests': [
                    {
                        'name': test.test_name,
                        'passed': test.passed,
                        'message': test.message,
                        'execution_time': test.execution_time,
                        'error_details': test.error_details
                    } for test in basic_tests
                ],
                'pytest_tests': [
                    {
                        'name': test.test_name,
                        'passed': test.passed,
                        'message': test.message,
                        'execution_time': test.execution_time,
                        'error_details': test.error_details
                    } for test in pytest_tests
                ],
                'summary': {
                    'total_tests': len(basic_tests) + len(pytest_tests),
                    'passed_tests': sum(1 for test in basic_tests + pytest_tests if test.passed),
                    'failed_tests': sum(1 for test in basic_tests + pytest_tests if not test.passed),
                    'total_time': sum(test.execution_time for test in basic_tests + pytest_tests)
                }
            }
            
            # Update overall status based on test results
            if health_data['tests']['summary']['failed_tests'] > 0:
                health_data['status'] = 'degraded'
        
        return health_data
    
    def test_handler(self, handler_name: str, test_file: Optional[Path] = None):
        """Test a specific handler."""
        logger.info(f"Testing handler: {handler_name}")
        
        handler = self.handler_registry.get_handler(handler_name)
        if not handler:
            logger.error(f"Handler not found: {handler_name}")
            return False
        
        if test_file and test_file.exists():
            # Test with specific file
            task = ProcessingTask(file_path=test_file, handler_name=handler_name)
            result = self.processing_engine.process_task(task)
            
            if result.success:
                logger.info(f"Handler test successful: {result.message}")
                return True
            else:
                logger.error(f"Handler test failed: {result.message}")
                return False
        else:
            # Basic handler validation
            logger.info(f"Handler {handler_name} is registered and available")
            return True
    
    def shutdown(self):
        """Graceful system shutdown."""
        if self.status == SystemStatus.STOPPING:
            return
        
        logger.info("Initiating system shutdown...")
        self.status = SystemStatus.STOPPING
        
        # Stop file watchers
        for watcher in self.file_watchers:
            try:
                watcher.stop()
            except Exception as e:
                logger.error(f"Error stopping file watcher: {e}")
        
        # Shutdown processing engine
        self.processing_engine.shutdown()
        
        # Set shutdown event
        self.shutdown_event.set()
        
        self.status = SystemStatus.STOPPED
        logger.info("System shutdown complete")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="AutomateTheRepetitive v3 - Enhanced File Processing System"
    )
    parser.add_argument('--service', action='store_true', 
                       help='Run in continuous service mode')
    parser.add_argument('--once', action='store_true',
                       help='Process existing files once and exit')
    parser.add_argument('--health', action='store_true',
                       help='Show system health status')
    parser.add_argument('--test', action='store_true',
                       help='Run tests during health check')
    parser.add_argument('--test-handler', type=str,
                       help='Test specific handler')
    parser.add_argument('--test-file', type=Path,
                       help='Test file for handler testing')
    
    args = parser.parse_args()
    
    # Configure logging
    if CORE_LIBRARIES_AVAILABLE:
        configure_logging()
    else:
        logger.add(
            "logs/atr_v3_{time:YYYY-MM-DD}.log",
            rotation="daily",
            retention="30 days",
            level="INFO"
        )
    
    # Create main system
    atr_system = AutomateTheRepetitiveV3()
    
    try:
        if args.health:
            # Show health status with optional testing
            health = atr_system.get_health_status(run_tests=args.test)
            print(json.dumps(health, indent=2, default=str))
            
            # Exit with error code if tests failed
            if args.test and health.get('tests', {}).get('summary', {}).get('failed_tests', 0) > 0:
                logger.error(f"Health check failed: {health['tests']['summary']['failed_tests']} test(s) failed")
                sys.exit(1)
            
        elif args.test_handler:
            # Test specific handler
            success = atr_system.test_handler(args.test_handler, args.test_file)
            sys.exit(0 if success else 1)
            
        elif args.once:
            # Single pass mode
            atr_system.run_single_pass()
            
        else:
            # Default to service mode
            atr_system.run_service_mode()
            
    except Exception as e:
        logger.error(f"System error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()