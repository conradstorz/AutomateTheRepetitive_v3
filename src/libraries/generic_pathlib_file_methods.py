"""
This module contains common functions for handling files using the pathlib library.
"""

from loguru import logger
from pathlib import Path
import re
import os
import time
import unicodedata

# List of valid SUFFIXs (expand as needed)
VALID_SUFFIXS = {
    '.txt', '.pdf', '.doc', '.docx', '.odt', '.rtf', '.tex', '.wpd',
    '.xls', '.xlsx', '.ods', '.csv',
    '.ppt', '.pptx', '.odp',
    '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.svg',
    '.mp3', '.wav', '.aac', '.flac', '.ogg',
    '.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv',
    '.zip', '.tar', '.gz', '.rar', '.7z',
    '.html', '.css', '.js', '.py', '.java', '.c', '.cpp', '.xml', '.json', '.yml',
    '.iso', '.exe', '.dll'
}

@logger.catch()
def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename by removing or replacing invalid characters.

    This method normalizes the filename, removes any non-alphanumeric characters,
    and replaces spaces or hyphens with underscores. It also ensures that no
    periods are present in the filename unless it's part of a valid file SUFFIX.

    :param filename: The original filename to sanitize.
    :type filename: str
    :return: The sanitized filename.
    :rtype: str
    :raises ValueError: If the filename is empty or None.
    """
    if not filename:
        logger.error("Filename is empty or None.")
        raise ValueError("Filename cannot be empty or None")

    filepath = Path(filename)
    file_SUFFIX = filepath.suffix if filepath.suffix in VALID_SUFFIXS else ''
    base_filename = filepath.stem if file_SUFFIX else filepath.name

    logger.debug(f"Sanitizing string: {base_filename}")

    # Normalize Unicode characters to decomposed form (NFKD)
    sanitized = unicodedata.normalize('NFKD', base_filename)

    # Remove any character that is not ASCII (0-127)
    # First remove unicode characters
    sanitized = re.sub(r'[^\x00-\x7F]+', '', sanitized)
    # Remove any character that is not a word character, space, or hyphen
    sanitized = re.sub(r'[^\w\s-]', '', sanitized).strip().lower()
    # Replace multiple spaces or hyphens with a single underscore
    sanitized = re.sub(r'[-\s]+', '_', sanitized)


    sanitized_filename = f"{sanitized}{file_SUFFIX}"

    logger.debug(f"Sanitized filename: {sanitized_filename}")
    return sanitized_filename

@logger.catch()
def is_valid_SUFFIX(file_SUFFIX: str) -> bool:
    """
    Validate whether the given file SUFFIX is in the predefined list of valid SUFFIXs.

    :param file_SUFFIX: The SUFFIX to validate.
    :type file_SUFFIX: str
    :return: True if the SUFFIX is valid, False otherwise.
    :rtype: bool
    """
    return file_SUFFIX in VALID_SUFFIXS

@logger.catch()
def move_file(source: Path, destination: Path) -> bool:
    """
    Move a file from the source path to the destination path.

    If the destination directory does not exist, it will be created.
    The function also verifies that the move was successful by checking the existence
    of the source and destination files and comparing their sizes.

    :param source: The path to the source file.
    :type source: pathlib.Path
    :param destination: The path to the destination file.
    :type destination: pathlib.Path
    :return: True if the move is successful, False otherwise.
    :rtype: bool
    :raises FileNotFoundError: If the source file does not exist.
    :raises PermissionError: If permission is denied during the move.
    :raises IsADirectoryError: If the source is a directory, not a file.
    """
    if not source.exists():
        logger.error(f"Source file {source} does not exist.")
        raise FileNotFoundError(f"Source file {source} does not exist.")

    destination.parent.mkdir(parents=True, exist_ok=True)
    source.rename(destination)
    logger.debug(f"Attempted move {source} to {destination}")

    
    if destination.exists() and not source.exists():
        logger.debug(f"Move verified: {source} is now at {destination}")
        return True
    else:
        logger.debug("Move verification failed.")
        if source.exists():
            logger.error(f"Verification failed: Source file {source} still exists, move did not occur.")
        if not destination.exists():
            logger.error(f"Verification failed: Destination file {destination} does not exist.")
        if source.exists() and destination.exists():
            source_size = os.path.getsize(source)
            destination_size = os.path.getsize(destination)
            if source_size != destination_size:
                logger.error(f"File sizes differ. Source: {source_size} bytes, Destination: {destination_size} bytes.")
        return False

@logger.catch()
def delete_file_and_verify(file_path: Path) -> bool:
    """
    Delete the file at the given path and verify that the deletion was successful.

    :param file_path: The path to the file to delete.
    :type file_path: pathlib.Path
    :return: True if the file was successfully deleted, False otherwise.
    :rtype: bool
    :raises FileNotFoundError: If the file does not exist.
    :raises PermissionError: If permission is denied when trying to delete the file.
    """
    if not file_path.exists():
        logger.error(f"File {file_path} does not exist. Nothing to delete.")
        #raise FileNotFoundError(f"File {file_path} does not exist.")
        return False

    file_path.unlink()
    logger.debug(f"Deleted file: {file_path}")


    if not file_path.exists():
        logger.debug(f"Deletion verified: {file_path} no longer exists.")
        return True
    else:
        logger.error(f"Verification failed: File {file_path} still exists after attempting deletion.")
        return False

@logger.catch()
def move_file_with_check(source: Path, destination: Path, retries: int = 3, delay: float = 2.0) -> bool:
    """
    Move a file from the source path to the destination path, with additional checks and duplicate handling.
    
    This function performs the move and then validates that the move was successful
    by comparing file existence. If the destination file already exists, it automatically
    generates a new filename with a numeric suffix to avoid conflicts.
    
    :param source: The path to the source file.
    :type source: pathlib.Path
    :param destination: The path to the destination file.
    :type destination: pathlib.Path
    :param retries: Number of retry attempts if the move fails.
    :type retries: int
    :param delay: Time (in seconds) to wait between retries.
    :type delay: float
    :return: True if the move is successful, False otherwise.
    :rtype: bool
    :raises FileNotFoundError: If the source file does not exist.
    :raises PermissionError: If permission is denied during the move.
    :raises IsADirectoryError: If the source is a directory, not a file.
    """
    logger.debug(f"Attempting to move file from {source} to {destination}")
    
    if not source.is_file():
        raise FileNotFoundError(f"Source file does not exist: {source}")
    
    # Ensure destination directory exists
    destination.parent.mkdir(parents=True, exist_ok=True)
    
    # Handle duplicate filenames by adding a number suffix
    original_destination = destination
    counter = 1
    
    while destination.exists():
        # Create a new filename with counter
        stem = original_destination.stem
        suffix = original_destination.suffix
        destination = original_destination.parent / f"{stem}_{counter:03d}{suffix}"
        counter += 1
        
        # Prevent infinite loop
        if counter > 999:
            logger.error(f"Too many duplicate files, giving up after 999 attempts for {original_destination}")
            return False
    
    attempt = 0
    while attempt < retries:
        try:
            # Perform the file move with pathlib
            source.rename(destination)
            
            # Verify the move by checking the existence of the destination and non-existence of source
            if destination.exists() and not source.exists():
                logger.debug(f"Move successful and verified: {source} to {destination}")
                if destination != original_destination:
                    logger.info(f"File renamed to avoid duplicate: {original_destination.name} -> {destination.name}")
                return True
            else:
                logger.error(f"Move verification failed for {source} to {destination}")
                
        except FileExistsError:
            # This shouldn't happen now with our duplicate checking, but handle it anyway
            logger.warning(f"Unexpected FileExistsError for {destination}, retrying with new name")
            destination = original_destination.parent / f"{original_destination.stem}_{counter:03d}{original_destination.suffix}"
            counter += 1
            
        except (PermissionError, OSError) as e:
            logger.warning(f"Attempt {attempt + 1}/{retries} failed with error: {e}")
            
        # Increment attempt and retry after a delay
        attempt += 1
        if attempt < retries:
            logger.warning(f"Retrying move attempt {attempt + 1}/{retries} after failure.")
            time.sleep(delay)
    
    logger.error(f"Failed to move file after {retries} attempts from {source} to {destination}")
    return False