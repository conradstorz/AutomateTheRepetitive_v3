import os
import sys
import shutil
import re
from datetime import datetime
from loguru import logger
import subprocess
from pathlib import Path
from .generic_pathlib_file_methods import move_file_with_check
from dateutil.parser import parse, ParserError


POWERSHELL_PATH = Path("/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe")
SUMATRA_WIN_PATH = Path(r"C:\Users\Conrad\AppData\Local\SumatraPDF\SumatraPDF.exe")
SUMATRA_WSL_PATH = Path("/mnt/c/Users/Conrad/AppData/Local/SumatraPDF/SumatraPDF.exe")

def _is_wsl() -> bool:
    # WSL exposes this env var; also presence of Windows PowerShell path is a good heuristic
    return ("WSL_DISTRO_NAME" in os.environ) or POWERSHELL_PATH.exists()

def _posix_to_windows_path(p: Path) -> str:

    """
    Convert /mnt/<drive>/... to Windows C:\... for Windows binaries.
    Raises if p is not under /mnt.
    """
    s = p.as_posix()
    if not s.startswith("/mnt/") or len(s) < 7:
        raise ValueError(f"Path not under /mnt: {p}")
    drive = s[5].upper()
    rest = s[7:].replace("/", "\\")
    return f"{drive}:\\{rest}"
@logger.catch()
def archive_original_file(input_filename: Path, destination: Path) -> bool:
    """
    Move the original file to a new location with duplicate handling.

    Args:
        input_filename (Path): Original input file name path complete.
        destination (Path): Path to the destination directory.
        
    Returns:
        bool: True if the file was successfully moved, False otherwise.
    """
    destination_filename = destination / input_filename.name
    
    # move the file
    success = move_file_with_check(input_filename, destination_filename)
    
    if success:
        logger.debug(f"Successfully moved original file from {input_filename} to {destination}")
        return True
    else:
        logger.error(f"Failed to move original file from {input_filename} to {destination}")
        return False

@logger.catch()
def print_pdf_using_os_subprocess(file_path, printer_name=None):
    """
    Print a PDF using Windows printing:
    - On Windows: use SumatraPDF if present; else Start-Process -Verb Print.
    - On WSL: ensure the PDF is accessible from Windows (under /mnt/<drive>),
      then either call SumatraPDF.exe directly or use PowerShell Start-Process -Verb Print.
    """
    pdf = Path(file_path)

    if not pdf.exists():
        raise FileNotFoundError(f"PDF to print not found: {pdf}")

    # ---------- Native Windows ----------
    if sys.platform.startswith("win"):
        logger.debug("Detected native Windows environment.")
        if SUMATRA_WIN_PATH.exists() and printer_name:
            cmd = [
                str(SUMATRA_WIN_PATH),
                "-silent",
                "-print-to", str(printer_name),
                "-exit-on-print",
                str(pdf),
            ]
            logger.debug(f"Printing via SumatraPDF (Windows): {cmd}")
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                logger.error(f"SumatraPDF failed rc={res.returncode}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
                res.check_returncode()
            return

        # Fallback: Windows shell print to default printer
        ps_cmd = [
            "powershell.exe", "-NoProfile", "-Command",
            f"Start-Process -FilePath '{str(pdf)}' -Verb Print"
        ]
        logger.debug(f"Printing via Start-Process (Windows): {ps_cmd}")
        res = subprocess.run(ps_cmd, capture_output=True, text=True)
        if res.returncode != 0:
            logger.error(f"PowerShell failed rc={res.returncode}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
            res.check_returncode()
        return

    # ---------- WSL ----------
    if _is_wsl():
        logger.debug("Detected WSL environment.")
        # Ensure the file is visible to Windows. If not under /mnt, copy to C:\Temp.
        win_visible_pdf = pdf
        try:
            win_path = _posix_to_windows_path(win_visible_pdf)
        except Exception:
            temp_dir = Path("/mnt/c/Temp")
            temp_dir.mkdir(parents=True, exist_ok=True)
            win_visible_pdf = temp_dir / pdf.name
            logger.debug(f"Copying PDF to Windows-visible path: {win_visible_pdf}")
            shutil.copy2(pdf, win_visible_pdf)
            win_path = _posix_to_windows_path(win_visible_pdf)

        # Option A: Use Sumatra for explicit printer selection when provided
        if SUMATRA_WSL_PATH.exists() and printer_name:
            cmd = [
                str(SUMATRA_WSL_PATH),
                "-silent",
                "-print-to", str(printer_name),
                "-exit-on-print",
                win_path,  # IMPORTANT: Windows-style path for a Windows exe
            ]
            logger.debug(f"Printing via SumatraPDF.exe (WSL->Windows): {cmd}")
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                logger.error(f"SumatraPDF failed rc={res.returncode}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
                res.check_returncode()
            return

        # Option B: Your requested strategy — Start-Process -Verb Print (uses Windows default printer)
        ps = str(POWERSHELL_PATH) if POWERSHELL_PATH.exists() else "powershell.exe"
        ps_cmd = [
            ps, "-NoProfile", "-Command",
            f"Start-Process -FilePath '{win_path}' -Verb Print"
        ]
        logger.debug(f"Printing via Start-Process (WSL->Windows): {ps_cmd}")
        res = subprocess.run(ps_cmd, capture_output=True, text=True)
        if res.returncode != 0:
            logger.error(f"PowerShell failed rc={res.returncode}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
            res.check_returncode()
        return

    # ---------- Pure Linux (no Windows available) ----------
    raise RuntimeError(
        "This print function targets Windows printing. "
        "You appear to be on pure Linux without Windows access. "
        "Install CUPS/driver and use a Linux print path instead."
    )

@logger.catch()
def is_date_valid(date_str):
    formats = ["%Y%b%d", "%Y%m%d", "%Y-%m-%d"]
    min_date = datetime(1970, 1, 1)
    max_date = datetime(2170, 1, 1)
    for fmt in formats:
        try:
            # Parse the date string
            date_obj = datetime.strptime(date_str, fmt)
            # test the truth of the valid date range
            return min_date <= date_obj <= max_date
        except (TypeError, ValueError):
            continue
    return False

@logger.catch()
def extract_dates(string):
    # Define patterns to match different date formats
    patterns = [
        r"(\d{4})[-_]?(\d{2})[-_]?(\d{2})",  # YYYY-MM-DD or YYYY_MM_DD
        r"(\d{1,2})-(\d{1,2})-(\d{4})",  # MM-DD-YYYY
        r"(\d{4})(\d{2})(\d{2})",  # YYYYMMDD
        r"(\d{4})([a-zA-Z]{3})(\d{2})",  # YYYYmonDD
        r"([A-Za-z]+) (\d{1,2}), (\d{4})",  # Month DD, YYYY
        r"\b(\d{1,2})(\d{1,2})(\d{4})\b",  # Handle formats like '4212024'
    ]

    found_dates = set()  # Use a set to avoid duplicates

    # Try each pattern to find dates
    for pattern in patterns:
        matches = re.findall(pattern, string)
        for match in matches:
            try:
                if pattern == patterns[0]:  # YYYY-MM-DD or YYYY_MM_DD
                    date_str = f"{match[0]}-{match[1].zfill(2)}-{match[2].zfill(2)}"
                elif pattern == patterns[1]:  # MM-DD-YYYY
                    date_str = f"{match[2]}-{match[0].zfill(2)}-{match[1].zfill(2)}"
                elif pattern == patterns[2]:  # YYYYMMDD
                    date_str = f"{match[0]}-{match[1].zfill(2)}-{match[2].zfill(2)}"
                elif pattern == patterns[3]:  # YYYYmonDD
                    month = datetime.strptime(match[1].lower(), "%b").strftime("%m")
                    date_str = f"{match[0]}-{month}-{match[2].zfill(2)}"
                elif pattern == patterns[4]:  # Month DD, YYYY
                    month = datetime.strptime(match[0][:3].lower(), "%b").strftime("%m")
                    date_str = f"{match[2]}-{month}-{match[1].zfill(2)}"
                elif pattern == patterns[5]:  # MMDDYYYY
                    date_str = f"{match[2]}-{match[0].zfill(2)}-{match[1].zfill(2)}"

                # Validate and add the date
                if is_date_valid(date_str):
                    found_dates.add(date_str)
            except ValueError:
                continue

    # If no valid dates found, return an empty list
    if not found_dates:
        return []

    # Convert the date strings to datetime objects and sort them
    date_objects = [datetime.strptime(date, "%Y-%m-%d") for date in found_dates]
    extracted_dates = sorted(date_objects)

    # Convert the sorted datetime objects back to strings
    sorted_date_strings = [date.strftime("%Y-%m-%d") for date in extracted_dates]

    return sorted_date_strings

@logger.catch()
def extract_date_from_filename(fname):
    """the filename contains the date the report was run.
    extract and return the date string
    # TODO return a list of all dates found in filename
    """
    datestring = "xxxxxxxx"
    logger.debug("Processing: " + str(fname))
    parts = str(fname).replace("_", "-").split("-")
    logger.debug(f"fname split result: {parts}")
    for part in parts:
        try:
            datestring = parse(part).strftime("%Y%m%d")
        except ParserError as e:
            logger.debug(f"Date not found Error: {e}")
    reds = extract_date_from_filename_using_regularExpressions(fname)
    if datestring == "xxxxxxxx":
        if reds == "xxxxxxxx":
            logger.error("No datestring found.")
        else:
            return reds
    return datestring

@logger.catch()
def extract_date_from_filename_using_regularExpressions(fname):

    # The filename contains the date the report was run.
    # Extract and return the date string.

    datestring = "xxxxxxxx"
    logger.debug("Processing: " + str(fname))

    # Regular expression patterns for different date formats
    date_patterns = [
        r"\b\d{4}-\d{2}-\d{2}\b",  # YYYY-MM-DD
        r"\b\d{2}-\d{2}-\d{4}\b",  # DD-MM-YYYY
        r"\b\d{4}_\d{2}_\d{2}\b",  # YYYY_MM_DD
        r"\b\d{2}_\d{2}_\d{4}\b",  # DD_MM_YYYY
        r"\b\d{8}\b",  # YYYYMMDD or DDMMYYYY
    ]

    for pattern in date_patterns:
        match = re.search(pattern, fname)
        if match:
            date_str = match.group()
            logger.debug(f"Found date string: {date_str}")
            try:
                # Attempt to parse the date string
                datestring = parse(date_str).strftime("%Y%m%d")
                break
            except ParserError as e:
                logger.debug(f"Date parsing error: {e}")

    if datestring == "xxxxxxxx":
        logger.debug("No valid date found in filename.")

    return datestring