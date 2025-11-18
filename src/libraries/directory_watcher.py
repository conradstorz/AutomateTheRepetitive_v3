#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Directory Watcher and File Management Classes

Comprehensive file management system for AutomateTheRepetitive framework providing:
- DirectoryWatcher class for monitoring directories
- File operation classes for safe file handling
- Archive management with organization
- File filtering and pattern matching
- Event-driven file processing

This combines the existing functions with new OOP classes that main.py expects.
"""

from pathlib import Path
from loguru import logger
import time
import sys
import threading
import queue
from datetime import datetime
from typing import List, Dict, Optional, Callable, Any, Set
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import fnmatch
import os

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False
    logger.warning("watchdog not available. Will use polling-based monitoring.")

from .generic_pathlib_file_methods import move_file_with_check

# Configuration constants
ARCHIVE_FOLDER = Path("/mnt/d/Users/Conrad/Downloads/Archive_misc/")  # for files that are ignored


class FileEvent(Enum):
    """File system event types."""
    CREATED = "created"
    MODIFIED = "modified"  
    DELETED = "deleted"
    MOVED = "moved"


class WatcherStatus(Enum):
    """Directory watcher status."""
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"


@dataclass
class FileChangeEvent:
    """Data class for file change events."""
    event_type: FileEvent
    file_path: Path
    timestamp: datetime = field(default_factory=datetime.now)
    old_path: Optional[Path] = None  # For move events


@dataclass
class WatcherConfiguration:
    """Configuration for directory watchers."""
    directory: Path
    file_patterns: List[str] = field(default_factory=lambda: ['*'])
    ignore_patterns: List[str] = field(default_factory=lambda: ['.tmp', '.part', '.crdownload'])
    ignore_directories: bool = True
    recursive: bool = False
    polling_interval: float = 1.0  # seconds
    use_watchdog: bool = True


class FileFilter:
    """File filtering utility."""
    
    def __init__(self, patterns: List[str] = None, ignore_patterns: List[str] = None):
        """
        Initialize file filter.
        
        Args:
            patterns: List of patterns to match (e.g., ['*.txt', '*.csv'])
            ignore_patterns: List of patterns to ignore (e.g., ['.tmp', '.part'])
        """
        self.patterns = patterns or ['*']
        self.ignore_patterns = ignore_patterns or []
    
    def should_process_file(self, file_path: Path) -> bool:
        """Check if file should be processed based on patterns."""
        filename = file_path.name
        
        # Check ignore patterns first
        for ignore_pattern in self.ignore_patterns:
            if fnmatch.fnmatch(filename, ignore_pattern) or filename.endswith(ignore_pattern):
                return False
        
        # Check include patterns
        for pattern in self.patterns:
            if fnmatch.fnmatch(filename, pattern):
                return True
                
        return False


class FileArchiver:
    """File archiving and organization utility."""
    
    def __init__(self, archive_base: Path = None):
        """
        Initialize file archiver.
        
        Args:
            archive_base: Base directory for archives (defaults to ARCHIVE_FOLDER)
        """
        self.archive_base = archive_base or ARCHIVE_FOLDER
        self.archive_base.mkdir(parents=True, exist_ok=True)
    
    def archive_file(self, file_path: Path, category: str = "misc") -> Path:
        """
        Archive a file to the organized structure.
        
        Args:
            file_path: File to archive
            category: Category for organization (e.g., 'processed', 'ignored', 'failed')
            
        Returns:
            Path to archived file
        """
        try:
            # Create category directory
            category_dir = self.archive_base / category
            category_dir.mkdir(parents=True, exist_ok=True)
            
            # Create date-based subdirectory
            date_dir = category_dir / datetime.now().strftime('%Y-%m-%d')
            date_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate unique filename if needed
            archive_path = date_dir / file_path.name
            counter = 1
            while archive_path.exists():
                stem = file_path.stem
                suffix = file_path.suffix
                archive_path = date_dir / f"{stem}_{counter}{suffix}"
                counter += 1
            
            # Move file to archive
            move_file_with_check(file_path, archive_path)
            logger.info(f"Archived file: {file_path} -> {archive_path}")
            
            return archive_path
            
        except Exception as e:
            logger.error(f"Failed to archive file {file_path}: {e}")
            raise


class FileHandler(ABC):
    """Abstract base class for file event handlers."""
    
    @abstractmethod
    def handle_file_event(self, event: FileChangeEvent) -> bool:
        """Handle a file event. Return True if handled successfully."""
        pass


class CallbackFileHandler(FileHandler):
    """File handler that calls a callback function."""
    
    def __init__(self, callback: Callable[[Path], None]):
        """Initialize with callback function."""
        self.callback = callback
    
    def handle_file_event(self, event: FileChangeEvent) -> bool:
        """Call the callback function for file events."""
        try:
            if event.event_type == FileEvent.CREATED:
                self.callback(event.file_path)
                return True
        except Exception as e:
            logger.error(f"Callback handler error: {e}")
            return False
        return True


class DirectoryWatcher:
    """
    Directory watcher class that monitors directories for file changes.
    
    This class provides the interface expected by main.py and wraps the
    existing monitoring functions.
    """
    
    def __init__(self, directory: Path, callback: Callable[[Path], None] = None, 
                 file_patterns: List[str] = None, config: WatcherConfiguration = None):
        """
        Initialize directory watcher.
        
        Args:
            directory: Directory to watch
            callback: Callback function for file events
            file_patterns: List of file patterns to watch
            config: Optional watcher configuration
        """
        self.directory = Path(directory)
        
        # Create configuration
        if config:
            self.config = config
        else:
            self.config = WatcherConfiguration(
                directory=self.directory,
                file_patterns=file_patterns or ['*']
            )
        
        # Initialize components
        self.file_filter = FileFilter(self.config.file_patterns, self.config.ignore_patterns)
        self.file_archiver = FileArchiver()
        
        # Set up file handler
        if callback:
            self.file_handler = CallbackFileHandler(callback)
        else:
            self.file_handler = None
        
        # Watcher state
        self.status = WatcherStatus.STOPPED
        self.observer = None
        self._stop_event = threading.Event()
        self._polling_thread = None
        self._event_queue = queue.Queue()
        self._known_files = set()
        
        # Initialize known files
        self._scan_initial_files()
        
        logger.info(f"DirectoryWatcher initialized for: {self.directory}")
        logger.info(f"File patterns: {self.config.file_patterns}")
        logger.info(f"Using watchdog: {WATCHDOG_AVAILABLE and self.config.use_watchdog}")
    
    def _scan_initial_files(self):
        """Scan directory for initial files."""
        try:
            if self.directory.exists():
                for file_path in self.directory.rglob('*' if self.config.recursive else '*'):
                    if file_path.is_file():
                        self._known_files.add(file_path)
        except Exception as e:
            logger.error(f"Failed to scan initial files: {e}")
    
    def start(self):
        """Start monitoring the directory."""
        if self.status == WatcherStatus.RUNNING:
            logger.warning("Watcher already running")
            return
        
        try:
            self.status = WatcherStatus.RUNNING
            self._stop_event.clear()
            
            if WATCHDOG_AVAILABLE and self.config.use_watchdog:
                self._start_watchdog()
            else:
                self._start_polling()
                
            logger.info(f"Started watching directory: {self.directory}")
            
        except Exception as e:
            self.status = WatcherStatus.ERROR
            logger.error(f"Failed to start directory watcher: {e}")
            raise
    
    def stop(self):
        """Stop monitoring the directory."""
        if self.status == WatcherStatus.STOPPED:
            return
        
        try:
            self.status = WatcherStatus.STOPPED
            self._stop_event.set()
            
            if self.observer:
                self.observer.stop()
                self.observer.join(timeout=5)
                self.observer = None
            
            if self._polling_thread:
                self._polling_thread.join(timeout=5)
                self._polling_thread = None
            
            logger.info(f"Stopped watching directory: {self.directory}")
            
        except Exception as e:
            logger.error(f"Error stopping directory watcher: {e}")
    
    def _start_watchdog(self):
        """Start watchdog-based monitoring."""
        if not WATCHDOG_AVAILABLE:
            raise RuntimeError("Watchdog not available")
        
        class WatchdogHandler(FileSystemEventHandler):
            def __init__(self, watcher):
                self.watcher = watcher
            
            def on_created(self, event):
                if not event.is_directory:
                    self.watcher._queue_event(FileEvent.CREATED, Path(event.src_path))
            
            def on_modified(self, event):
                if not event.is_directory:
                    self.watcher._queue_event(FileEvent.MODIFIED, Path(event.src_path))
            
            def on_moved(self, event):
                if not event.is_directory:
                    self.watcher._queue_event(FileEvent.MOVED, Path(event.dest_path), Path(event.src_path))
        
        self.observer = Observer()
        handler = WatchdogHandler(self)
        self.observer.schedule(handler, str(self.directory), recursive=self.config.recursive)
        self.observer.start()
        
        # Start event processing thread
        self._start_event_processor()
    
    def _start_polling(self):
        """Start polling-based monitoring."""
        self._polling_thread = threading.Thread(target=self._polling_loop, daemon=True)
        self._polling_thread.start()
        
        # Start event processing thread
        self._start_event_processor()
    
    def _polling_loop(self):
        """Polling loop for checking file changes."""
        while not self._stop_event.is_set():
            try:
                current_files = set()
                
                # Scan for files
                if self.directory.exists():
                    pattern = '**/*' if self.config.recursive else '*'
                    for file_path in self.directory.glob(pattern):
                        if file_path.is_file():
                            current_files.add(file_path)
                
                # Check for new files
                new_files = current_files - self._known_files
                for new_file in new_files:
                    self._queue_event(FileEvent.CREATED, new_file)
                
                # Update known files
                self._known_files = current_files
                
                time.sleep(self.config.polling_interval)
                
            except Exception as e:
                logger.error(f"Error in polling loop: {e}")
                time.sleep(1)
    
    def _start_event_processor(self):
        """Start event processing thread."""
        def process_events():
            while not self._stop_event.is_set():
                try:
                    event = self._event_queue.get(timeout=0.1)
                    self._process_event(event)
                    self._event_queue.task_done()
                except queue.Empty:
                    continue
                except Exception as e:
                    logger.error(f"Error processing event: {e}")
        
        processor_thread = threading.Thread(target=process_events, daemon=True)
        processor_thread.start()
    
    def _queue_event(self, event_type: FileEvent, file_path: Path, old_path: Path = None):
        """Queue a file event for processing."""
        event = FileChangeEvent(
            event_type=event_type,
            file_path=file_path,
            old_path=old_path
        )
        self._event_queue.put(event)
    
    def _process_event(self, event: FileChangeEvent):
        """Process a file event."""
        try:
            # Apply file filtering
            if not self.file_filter.should_process_file(event.file_path):
                logger.debug(f"Ignoring file (filtered): {event.file_path}")
                return
            
            # Wait a moment for file to stabilize (handle partial writes)
            if event.event_type == FileEvent.CREATED:
                time.sleep(0.1)
                if not event.file_path.exists():
                    return  # File was deleted before we could process it
            
            # Call file handler if available
            if self.file_handler:
                try:
                    success = self.file_handler.handle_file_event(event)
                    if success:
                        logger.debug(f"Successfully handled file event: {event.file_path}")
                except Exception as e:
                    logger.error(f"File handler error for {event.file_path}: {e}")
            
        except Exception as e:
            logger.error(f"Error processing file event {event.file_path}: {e}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get watcher status information."""
        return {
            "status": self.status.value,
            "directory": str(self.directory),
            "file_patterns": self.config.file_patterns,
            "ignore_patterns": self.config.ignore_patterns,
            "recursive": self.config.recursive,
            "using_watchdog": bool(self.observer),
            "known_files_count": len(self._known_files),
            "queue_size": self._event_queue.qsize()
        }

logger.catch()
def get_first_new_file(directory_to_watch, pickle_file, ignore_SUFFIXs=None):
    """
    Checks the download directory, renames new files by appending a timestamp,
    removes missing filenames from pickle, and returns the first new filename it finds.
    Updates the pickle file.

    :param directory_to_watch: Directory to monitor for new files
    :type directory_to_watch: str or Path
    :param pickle_file: Path to the pickle file for storing filenames
    :type pickle_file: str or Path
    :param ignore_SUFFIXs: List of file SUFFIXs to ignore (e.g., ['.tmp', '.part'])
    :type ignore_SUFFIXs: list of str or None
    :return: The first new filename found, or None if no new files
    :rtype: str or None
    """
    def give_file_uniquie_name(filename, directry):
        # Loop to ensure no duplicate filename exists and rename the file by appending a timestamp to avoid conflicts
        new_file_path = Path(str(filename))  # This is trying to ensure a copy not a pointer reference
        while new_file_path.exists():  # TODO does this need to check for file/directory status? make sure it doesn't create a name thats too long
            timestamp = datetime.now().strftime("%M%S")
            timestamp = f"({timestamp})"
            new_filename = f"{filename.stem}_{timestamp}{filename.suffix}"
            new_file_path = directry / new_filename
            time.sleep(1)  # slow the pace   TODO make this non-blocking by making a loop of 1/100 a second per

        return new_file_path


    directory_to_watch = Path(directory_to_watch)
    # pickle_file = Path(pickle_file)
    ignore_SUFFIXs = ignore_SUFFIXs or []  # This is a good way to avoid the mutable variable problem
    #logger.debug(f'Checking watched directory {directory_to_watch} for new files while ignoring {ignore_SUFFIXs}')

    """
    # Load existing filenames from pickle
    if pickle_file.exists():
        with pickle_file.open('rb') as pf:
            existing_files = pickle.load(pf)
    else:
        existing_files = set()
    """

    # Update the list of files in the directory
    try:
        current_files = set(directory_to_watch.iterdir())
    except FileNotFoundError as e:
        logger.error(f'Could not access directory: {e}')
        sys.exit(0)  # TODO re-raise error

    new_files = {f for f in current_files if f.is_file()}

    if new_files == {}:
        logger.debug("No new files found.")
        # clean up any ignored files
        old_files = current_files - new_files
        for file in old_files:
            new_name = give_file_uniquie_name(file, directory_to_watch)
            file.rename(new_name)
            logger.debug(f"Renamed file: {file.name} -> {new_name}")
        return None

    # Process the first new file
    for new_file in new_files:
        new_file_path = new_file
        logger.info(f"New file found '{new_file.name}' in '{directory_to_watch.name}'")

        """
        # Update the pickle file with the new filename
        existing_files.add(new_file)
        with pickle_file.open('wb') as pf:
            pickle.dump(existing_files, pf)
        """

        if new_file.suffix in ignore_SUFFIXs:
            logger.debug('Ignoring.')  
            continue

        new_file_path = give_file_uniquie_name(new_file, directory_to_watch)
        if new_file_path == new_file:
            return str(new_file_path)
        
        new_file.rename(new_file_path)
        logger.debug(f"Renamed file: {new_file.name} -> {new_file_path}")
        
        """
        # Update the pickle file with the new filename
        existing_files.add(new_file_path)
        with pickle_file.open('wb') as pf:
            pickle.dump(existing_files, pf)
        """

        return str(new_file_path)
    return None


@logger.catch()
def monitor_download_directory(directory_to_watch, file_processor, delay=1):
    """
    Monitors the specified directory for new files, processes them using the provided file_processor,
    and logs the progress. Ignores certain file types.

    :param directory_to_watch: Directory to monitor for new files
    :type directory_to_watch: str or Path
    :param file_processor: Object responsible for processing new files
    :type file_processor: object
    :param delay: Time delay between checks for new files, in seconds, defaults to 1
    :type delay: int, optional
    :return: True when the monitoring loop exits
    :rtype: bool
    """

    def indicate_progress(count):
        """
        Displays progress by printing a dot to the console periodically.

        :param count: Current progress count
        :type count: int
        :return: Updated progress count
        :rtype: int
        """
        count += 1  # don't let ChatGPT or Perplexity change this to count = +1
        sys.stdout.write('.')
        sys.stdout.flush()    
        if count > 30:
            sys.stdout.write('\n')
            sys.stdout.flush()           
            count = 0 
        return count
    
    logger.info(f"Starting directory watcher on {directory_to_watch}")
    loops = 0
    try:
        while True:
            loops = indicate_progress(loops)  
            new_file = get_first_new_file(directory_to_watch, "./download_history_file.pkl", ignore_SUFFIXs=['.download', '.tmp', '.part', '.crdownload'])
            if new_file:
                time.sleep(1)  # allow the filesystem to settle before proceeding
                new_file = Path(new_file)
                if new_file.suffix in [".ini", ".png"]:
                    logger.debug(f"Ignoring file found: {new_file=}")
                    # Lets move this file to misc storage folder
                    new_file_path = Path(ARCHIVE_FOLDER) / new_file.stem
                    logger.debug(f"New destination: {new_file_path=}")
                    move_file_with_check(new_file, new_file_path)                    
                else:                    
                    logger.debug(f'File found to attempt processing {new_file}')
                    # Send this filename to be matched to a 'handler'
                    file_processor.process(directory_to_watch / new_file)
            loop = delay
            while loop > 0:  # Set the pace for how often to look for new files.
                time.sleep(0.1)  # Don't block processing of other code for more than 1 tenth of a second
                loop -= 0.1

    except KeyboardInterrupt:
        logger.info("Keyboard interrupt detected.")
        logger.info("Directory watcher stopped")
    return True


"""
# Example usage
new_file = get_first_new_file("./", "./pickle_file.pkl")
if new_file:
    logger.info(f"New file detected: {new_file}")
else:
    logger.info("No new files detected.")
"""