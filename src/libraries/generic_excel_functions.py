import pandas as pd
import os
from pathlib import Path
from loguru import logger
import time
from .generic_pathlib_file_methods import delete_file_and_verify
from fpdf import FPDF
import sys
import subprocess
import shutil

POWERSHELL_PATH = Path("/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe")

PRINTER_NAME = None  # Set your printer name here, or use 'None' for default

def _is_wsl() -> bool:
    # Detect WSL by env var or presence of Windows PowerShell path
    return ("WSL_DISTRO_NAME" in os.environ) or POWERSHELL_PATH.exists()

def _posix_to_windows_path(p: Path) -> str:
    """
    Convert a /mnt/<drive>/... path to Windows-style C:\\... for PowerShell.
    Raises if the path isn't under /mnt (i.e., not visible to Windows).
    """
    s = p.as_posix()
    if not s.startswith("/mnt/") or len(s) < 7:
        raise ValueError(f"Path not under /mnt: {p}")
    drive = s[5].upper()
    rest = s[7:].replace("/", "\\")
    return f"{drive}:\\{rest}"

@logger.catch()
def set_custom_excel_formatting(df, writer):
    """
    Formats Excel worksheet columns based on predefined styles and adjusts column widths.

    Parameters:
        df (pd.DataFrame): The DataFrame to format.
        writer (pd.ExcelWriter): The Excel writer object containing the workbook and worksheet.

    Returns:
        bool: True if formatting is successfully applied.
    """
    column_details = {
        "Alpha Columns": {
            "Device Number", "Bill to Biz Code", "Location", "Device_ID", "Date", "Location Name",
            "Cellphone Revenue", "Cash Money Revenue", "Total Revenues", "Music License Fees", 
            "Total to split", "Your Share", "Storz Share"
        },
        "Currency Columns": {
            "Reject Balance", "Balance", "Today's Float", "Total Surcharge", "Total Dispn", 
            "Biz Surch", "Biz Intchng", "Biz Addl Rev", "Biz Cred/Debt", "Business Total Income", 
            "Surch", "Avg WD", "Surch amt", "Settled", "DayVaultAVG", "Comm Due", "An_Net_Incm", 
            "surch", "Daily_Disp", "Curr_Assets", "Assets", "Earn_BIT", "Annual_Net_Income", 
            "Daily_Dispense", "Current_Assets", "Earnings_BIT", "Commission_Due", "_surch", 
            "_Assets", "Sales($)", "Amounts", "comm_rate", "Ducky Crane", "b-ball", "eDarts"
        },
        "Numeric Columns": {
            "SurWD Trxs", "Non-Sur WD#", "Inq Trxs", "Denial Trxs", "Reversal Trxs", "Total Trxs", 
            "An_SurWDs", "Annual_SurWDs", "WD Trxs"
        },
        "Percentage Columns": {
            "Surch%", "A_T_O", "p_Margin", "R_O_I", "_Surch%"
        }
    }

    logger.debug("Formatting column widths and styles...")

    workbook = writer.book
    worksheet = writer.sheets.get("Sheet1")
    if not worksheet:
        logger.error("Worksheet 'Sheet1' not found in the writer object.")
        return False

    # Define formats
    currency_format = workbook.add_format({"num_format": "$#,##0.00"})
    numeric_format = workbook.add_format({"num_format": "#,##0"})
    percentage_format = workbook.add_format({"num_format": "0%"})

    worksheet.set_zoom(90)

    # Collect missing columns and their sample data
    missing_columns = []
    missing_column_samples = {}
    
    for i, col in enumerate(df.columns):
        column_width = max(df[col].astype(str).str.len().max(), len(str(col))) + 2

        if col in column_details["Alpha Columns"]:
            worksheet.set_column(i, i, column_width)
        elif col in column_details["Currency Columns"]:
            worksheet.set_column(i, i, column_width, currency_format)
        elif col in column_details["Numeric Columns"]:
            worksheet.set_column(i, i, column_width, numeric_format)
        elif col in column_details["Percentage Columns"]:
            worksheet.set_column(i, i, column_width, percentage_format)
        else:
            # Column not found in any formatting category
            missing_columns.append(col)
            # Collect sample data for this column
            samples = df[col].dropna().head(3).astype(str).tolist()
            missing_column_samples[col] = samples
            
            logger.warning(f"No detailed column formatting instructions found for: {col}")
            worksheet.set_column(i, i, column_width)

    # Auto-save missing column suggestions with sample data
    if missing_columns:
        _save_missing_column_suggestions(missing_column_samples)

    logger.debug("Column formatting successfully applied.")
    return True


@logger.catch()
def _save_missing_column_suggestions(missing_column_samples):
    """Save missing column suggestions with sample data to a JSON file."""
    try:
        import json
        from datetime import datetime
        
        config_file = Path("missing_column_formatting_suggestions.json")
        
        # Create suggestions with sample data
        suggestions = {}
        for col, samples in missing_column_samples.items():
            suggestions[col] = {
                "suggested_format_type": "Alpha Columns",  # Default to text
                "sample_data": samples,
                "auto_detected_on": datetime.now().isoformat(),
                "instructions": "Review sample data and move to appropriate format category in generic_excel_functions.py"
            }
        
        # Load existing suggestions if file exists
        existing_suggestions = {}
        if config_file.exists():
            with open(config_file, 'r') as f:
                existing_suggestions = json.load(f)
        
        # Merge with existing (don't overwrite existing entries)
        for col, suggestion in suggestions.items():
            if col not in existing_suggestions:
                existing_suggestions[col] = suggestion
        
        # Save updated suggestions
        with open(config_file, 'w') as f:
            json.dump(existing_suggestions, f, indent=2, sort_keys=True)
            
        logger.info(f"Saved formatting suggestions for {len(suggestions)} missing columns to {config_file}")
        
    except Exception as e:
        logger.error(f"Failed to save missing column suggestions: {e}")


@logger.catch()
def convert_dataframe_to_excel_with_formatting_and_save(filename, frame):
    """Takes a dataframe and outputs to excel file."""
    logger.debug('Applying formatting rules and write excel file...')
    apply_excel_formatting_to_dataframe_and_save_spreadsheet(filename, frame)
    time.sleep(1)  # Allow time for file to save
    logger.debug('Sending excel file to printer...')
    print_excel_file(filename)

@logger.catch()
def apply_excel_formatting_to_dataframe_and_save_spreadsheet(filename, frame):
    """Create an excel file on the default storage"""
    # clean up any old output file that exists
    logger.debug("Cleanup any old file left over from previous runs.")
    delete_file_and_verify(filename) 
    # Create a pandas ExcelWriter object
    logger.debug(f"Creating Excel object {filename} with {len(frame)} lines")
    with pd.ExcelWriter(filename, engine="xlsxwriter") as writer:
        # Write the DataFrame to the Excel file
        logger.debug("Writing DataFrame to Excel file")
        frame.to_excel(writer, startrow=1, sheet_name="Sheet1", index=False)
        logger.debug("Applying custom column formatting")
        set_custom_excel_formatting(frame, writer)
        logger.debug("All work done. Saving worksheet...")
        # File creation ends here and is saved automatically.

    return filename

@logger.catch()
def print_excel_file(filename):
    # Now we print
    logger.debug(f"Send processed excel file '{filename}' to printer...")
    # this should launch the system spreadsheet program and trigger the print function.
    # A possible failure mode here is that the output goes to the same destination as the last
    # destination used while working with the windows system print dialog which could be the wrong
    # printer or even the print to file option.

    file_path = Path(filename)

    if sys.platform.startswith('win'):
        import os
        os.startfile(filename, "print")
        logger.debug(f"Call to launch spreadsheet {filename} has returned.")
        return

    # NEW: WSL path — convert the XLSX to a PDF and hand off to Windows to print.
    if _is_wsl() and POWERSHELL_PATH.exists():
        try:
            # Prefer LibreOffice for faithful layout if available; otherwise fall back to the
            # existing lightweight convert_xlsx_2_pdf() generator (which summarizes data).
            pdf_path = file_path.with_suffix(".pdf")
            libre = shutil.which("libreoffice") or shutil.which("soffice")
            if libre:
                logger.debug("Converting to PDF with LibreOffice for printing via Windows...")
                # Ensure output lands next to the XLSX (then we may relocate to /mnt/c if needed)
                cmd = [libre, "--headless", "--convert-to", "pdf", "--outdir", str(file_path.parent), str(file_path)]
                res = subprocess.run(cmd, capture_output=True, text=True)
                if res.returncode != 0:
                    logger.warning(f"LibreOffice PDF conversion failed (rc={res.returncode}). STDERR:\n{res.stderr}")
                    raise RuntimeError("LibreOffice conversion failed; will try internal PDF creator.")
                if not pdf_path.exists():
                    raise FileNotFoundError(f"Expected PDF not found after LibreOffice conversion: {pdf_path}")
            else:
                logger.debug("LibreOffice not found; using internal PDF generator.")
                pdf_path = convert_xlsx_2_pdf(file_path)

            if not isinstance(pdf_path, Path):
                pdf_path = Path(pdf_path)

            # Windows can only see files under /mnt/<drive>. If not there, copy to /mnt/c/Temp.
            win_visible_pdf = pdf_path
            try:
                _ = _posix_to_windows_path(win_visible_pdf)  # validate visibility
            except Exception:
                safe_dir = Path("/mnt/c/Temp")
                safe_dir.mkdir(parents=True, exist_ok=True)
                win_visible_pdf = safe_dir / pdf_path.name
                logger.debug(f"Copying PDF to Windows-visible path: {win_visible_pdf}")
                shutil.copy2(pdf_path, win_visible_pdf)

            win_path_str = _posix_to_windows_path(win_visible_pdf)

            # Invoke Windows PowerShell to print the PDF to the Windows default printer.
            # This implements:
            #   /mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -Command "Start-Process 'C:\path\to\file.pdf' -Verb Print"
            ps_cmd = [
                str(POWERSHELL_PATH),
                "-NoProfile",
                "-Command",
                f"Start-Process -FilePath '{win_path_str}' -Verb Print"
            ]
            logger.debug(f"Printing via Windows PowerShell: {ps_cmd}")
            proc = subprocess.run(ps_cmd, capture_output=True, text=True)
            if proc.returncode != 0:
                logger.error(f"PowerShell print failed (rc={proc.returncode}). STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
                raise subprocess.CalledProcessError(proc.returncode, ps_cmd, proc.stdout, proc.stderr)

            logger.debug(f"Windows print invoked successfully for: {win_path_str}")

        except Exception as e:
            logger.error(f"WSL->Windows print path failed: {e}")
            # As a last resort on Linux environments, attempt direct headless print if available.
            libre = shutil.which("libreoffice") or shutil.which("soffice")
            if libre:
                logger.debug("Falling back to direct headless print via LibreOffice...")
                if PRINTER_NAME and PRINTER_NAME != "None":
                    cmd = [libre, "--headless", "--pt", PRINTER_NAME, str(file_path)]
                else:
                    cmd = [libre, "--headless", "--print-to-default", str(file_path)]
                subprocess.run(cmd, check=True)
            else:
                raise  # Re-raise so caller sees the failure

        logger.debug(f"Call to launch spreadsheet {filename} has returned.")
        return

    # Original Linux path (non-WSL): use LibreOffice or OpenOffice directly
    else:
        # Try LibreOffice or OpenOffice
        cmd = None
        if PRINTER_NAME and PRINTER_NAME != "None":
            cmd = ['libreoffice', '--headless', '--pt', PRINTER_NAME, str(filename)]
        else:
            cmd = ['libreoffice', '--headless', '--print-to-default', str(filename)]
        try:
            subprocess.run(cmd, check=True)
        except FileNotFoundError:
            # Fallback to soffice (OpenOffice)
            if PRINTER_NAME and PRINTER_NAME != "None":
                cmd = ['soffice', '--headless', '--pt', PRINTER_NAME, str(filename)]
            else:
                cmd = ['soffice', '--headless', '--print-to-default', str(filename)]
            subprocess.run(cmd, check=True)
    logger.debug(f"Call to launch spreadsheet {filename} has returned.")


@logger.catch()
def load_dataframe_from_excel_file(fname):
    try:
        # Load the Excel file
        file_path = Path(fname)

        # Ensure the file exists before trying to load it
        if not file_path.exists():
            raise FileNotFoundError(f"The file '{file_path}' does not exist.")

        # Load the Excel file using pandas
        excel_data = pd.ExcelFile(file_path)

        # Return the loaded Excel data
        return excel_data

    except FileNotFoundError as e:
        logger.error(f"Error: {e}")
    except ValueError as e:
        logger.error(f"Error: {e} - The file may not be a valid Excel file.")
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")

@logger.catch()
def convert_xlsx_2_pdf(fname, header=None, footer=None):
    """Converts an xlsx file into a pdf and saves back to same storage as original file.
    header must be a list of strings to be added one per line at the top of the PDF 
    and footer is the same for the bottom of each.
    """
    if header == None:
        header = ["Top of Page"]  # Default value

    if footer == None:
        footer = ["End"]  # Default value

    file_path = Path(fname)

    # Read the data from the first sheet
    try:
        data = pd.read_excel(file_path, sheet_name="Sheet1")
    except Exception as e:
        logger.error(f"ERROR reading data: {e}")
        return

    # Extract the labels and the data
    value_name = data.iloc[0].values
    row_data = data.iloc[1].values

    # Initialize a PDF object
    pdf = FPDF()

    # Add a page to the PDF
    pdf.add_page()

    # Set font for the PDF
    pdf.set_font("Arial", size=12)

    # Add any header lines
    for s in header:
        pdf.cell(200, 10, txt=s, ln=True, align="C")

    # Add a line break
    pdf.ln(10)

    # Adding the labels and their corresponding data
    for label, value in zip(value_name, row_data):
        pdf.cell(50, 10, f"{label}: ", border=1)
        pdf.cell(140, 10, f"{value}", border=1, ln=True)

    # Add a line break
    pdf.ln(10)

    # Add any footer
    for s in footer:
        pdf.cell(200, 10, txt=s, ln=True, align="C")

    # Save the PDF to a file
    pdf_output_path = fname.with_suffix(".pdf")
    pdf.output(pdf_output_path)

    logger.debug(f"PDF generated successfully at: {pdf_output_path}")
    return pdf_output_path