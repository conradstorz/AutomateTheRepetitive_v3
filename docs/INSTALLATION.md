# Installation Guide - AutomateTheRepetitive v3

## 📋 Prerequisites

### System Requirements

- **Operating System**: Windows 10/11, macOS 10.15+, or Linux (Ubuntu 20.04+)
- **Python**: Version 3.11 or higher
- **Memory**: Minimum 4GB RAM (8GB recommended for production)
- **Storage**: 2GB free space for application and temporary files
- **Network**: Internet access for email functionality and dependencies

### Required Software

1. **Python 3.11+**
   ```bash
   # Verify Python installation
   python --version
   # Should return Python 3.11.x or higher
   ```

2. **uv Package Manager** (Recommended)
   ```bash
   # Install uv (cross-platform)
   curl -LsSf https://astral.sh/uv/install.sh | sh
   
   # Or on Windows with PowerShell
   powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
   
   # Verify installation
   uv --version
   ```

3. **Git** (for version control)
   ```bash
   # Verify Git installation
   git --version
   ```

4. **Chrome Browser** (for PDF conversion)
   - Download from: https://www.google.com/chrome/
   - Ensure Chrome is installed and accessible from command line
   - Alternative: Firefox or WeasyPrint dependencies

## 🚀 Quick Installation

### Option 1: Clone from Repository

```bash
# Clone the repository
git clone https://github.com/your-org/AutomateTheRepetitive-v3.git
cd AutomateTheRepetitive-v3

# Install dependencies
uv sync

# Copy configuration template
cp config/.env.example config/.env

# Edit configuration (see Configuration section)
nano config/.env  # or your preferred editor

# Test installation
uv run python -c "import src.libraries.enhanced_base_handler; print('Installation successful!')"
```

### Option 2: Download Release

```bash
# Download latest release
curl -L https://github.com/your-org/AutomateTheRepetitive-v3/archive/v3.0.0.tar.gz -o atr-v3.tar.gz

# Extract and setup
tar -xzf atr-v3.tar.gz
cd AutomateTheRepetitive-v3-3.0.0

# Follow same steps as Option 1
uv sync
cp config/.env.example config/.env
```

## ⚙️ Detailed Configuration

### 1. Environment Configuration

Edit `config/.env` with your specific settings:

```bash
# Edit the configuration file
nano config/.env
```

**Required Settings:**

```env
# Email Configuration (REQUIRED)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@domain.com
SMTP_PASSWORD=your-app-password
IMAP_SERVER=imap.gmail.com

# Directories (REQUIRED)
DOWNLOADS_DIRECTORY=/path/to/downloads
ARCHIVE_DIRECTORY=/path/to/archive
```

**Optional Settings:**

```env
# Logging
LOG_LEVEL=INFO
LOG_DIRECTORY=./logs

# System
ENVIRONMENT=production
MAX_WORKERS=4
PROCESSING_TIMEOUT=300

# Notifications
NOTIFICATION_EMAILS=admin@company.com,manager@company.com
ERROR_NOTIFICATIONS=true

# Printer Settings (optional)
DEFAULT_PRINTER=HP LaserJet Pro
PRINT_TO_PDF=true
PDF_OUTPUT_DIR=./output
```

### 2. Email Configuration Details

#### Gmail Configuration

1. **Enable 2-Factor Authentication** on your Google account
2. **Generate App Password**:
   - Go to Google Account settings
   - Security → 2-Step Verification → App passwords
   - Generate password for "Mail"
   - Use this password in `SMTP_PASSWORD`

3. **Configuration Example**:
   ```env
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USERNAME=your-email@gmail.com
   SMTP_PASSWORD=your-app-password-here
   IMAP_SERVER=imap.gmail.com
   IMAP_PORT=993
   ```

#### Microsoft 365/Outlook Configuration

```env
SMTP_SERVER=smtp-mail.outlook.com
SMTP_PORT=587
SMTP_USERNAME=your-email@outlook.com
SMTP_PASSWORD=your-app-password
IMAP_SERVER=outlook.office365.com
IMAP_PORT=993
```

#### Custom SMTP Server

```env
SMTP_SERVER=mail.yourcompany.com
SMTP_PORT=587  # or 25, 465
SMTP_USERNAME=username
SMTP_PASSWORD=password
SMTP_USE_TLS=true
```

### 3. Directory Structure Setup

Create required directories:

```bash
# Create directories
mkdir -p downloads archive logs output temp

# Set appropriate permissions (Linux/macOS)
chmod 755 downloads archive logs output temp

# Verify structure
ls -la
```

**Directory Purposes:**
- `downloads/`: Incoming files to process
- `archive/`: Processed files backup
- `logs/`: Application logs
- `output/`: Generated reports and PDFs
- `temp/`: Temporary processing files

### 4. Printer Configuration (Optional)

#### Windows Printer Setup

```env
# Use Windows printer name exactly as shown in Settings
DEFAULT_PRINTER=HP LaserJet Pro M404dn

# Or enable PDF output instead
PRINT_TO_PDF=true
PDF_OUTPUT_DIR=C:\ATR\output
```

#### macOS/Linux Printer Setup

```bash
# List available printers
lpstat -p

# Configure in .env
DEFAULT_PRINTER=HP_LaserJet_Pro_M404dn
```

#### PDF-Only Mode (Recommended)

```env
# Disable physical printing, use PDF only
PRINT_TO_PDF=true
PDF_OUTPUT_DIR=./output
PRINTER_ENABLED=false
```

## 🧪 Installation Testing

### 1. Basic System Test

```bash
# Test Python environment
uv run python -c "
import sys
print(f'Python version: {sys.version}')
from src.libraries import enhanced_base_handler
print('✅ Core libraries imported successfully')
"
```

### 2. Dependencies Test

```bash
# Test all dependencies
uv run python -c "
import pandas as pd
import openpyxl
import loguru
from email.mime import multipart
print('✅ All dependencies available')
"
```

### 3. Email Configuration Test

```bash
# Test email connectivity
uv run python -c "
import os
from src.libraries.email_notifier import EmailNotifier
notifier = EmailNotifier()
print('✅ Email configuration loaded')
# Note: This doesn't send an email, just validates configuration
"
```

### 4. Handler Test

```bash
# Test handler loading
uv run python -c "
from src.handlers.Handler_process_simple_enhanced import Handler_process_simple_enhanced
handler = Handler_process_simple_enhanced()
print('✅ Handlers loaded successfully')
"
```

### 5. Full Integration Test

```bash
# Run the test suite
uv run pytest tests/ -v

# Or run a simple integration test
uv run python tests/test_integration.py
```

## 🐛 Common Installation Issues

### Issue 1: uv Not Found

**Error**: `command not found: uv`

**Solution**:
```bash
# Reinstall uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Add to PATH (add to ~/.bashrc or ~/.zshrc)
export PATH="$HOME/.cargo/bin:$PATH"

# Reload shell
source ~/.bashrc
```

### Issue 2: Python Version Issues

**Error**: `Python 3.11+ required`

**Solution**:
```bash
# Install Python 3.11+ using pyenv
curl https://pyenv.run | bash
pyenv install 3.11.7
pyenv global 3.11.7

# Or use system package manager
# Ubuntu/Debian
sudo apt update
sudo apt install python3.11 python3.11-pip

# macOS
brew install python@3.11
```

### Issue 3: Permission Errors

**Error**: `Permission denied` on directories

**Solution**:
```bash
# Fix permissions (Linux/macOS)
sudo chown -R $USER:$USER /path/to/AutomateTheRepetitive-v3
chmod -R 755 /path/to/AutomateTheRepetitive-v3

# Windows: Run as Administrator or adjust folder security
```

### Issue 4: Email Authentication

**Error**: `Authentication failed` for email

**Solutions**:
1. **Gmail**: Enable 2FA and use App Password
2. **Check firewall**: Ensure ports 587 (SMTP) and 993 (IMAP) are open
3. **Test credentials**:
   ```bash
   # Test SMTP connection
   uv run python -c "
   import smtplib
   server = smtplib.SMTP('smtp.gmail.com', 587)
   server.starttls()
   server.login('your-email', 'your-app-password')
   print('✅ SMTP connection successful')
   server.quit()
   "
   ```

### Issue 5: Missing Dependencies

**Error**: Various import errors

**Solution**:
```bash
# Clear cache and reinstall
uv cache clean
rm -rf .venv
uv sync --reinstall

# Or install specific missing packages
uv add package-name
```

### Issue 6: Chrome/PDF Issues

**Error**: Chrome not found for PDF conversion

**Solution**:
```bash
# Install Chrome
# Ubuntu/Debian
wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | sudo apt-key add -
sudo sh -c 'echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" >> /etc/apt/sources.list.d/google-chrome.list'
sudo apt update
sudo apt install google-chrome-stable

# Alternative: Use WeasyPrint
uv add weasyprint
# Configure PRINT_METHOD=weasyprint in .env
```

## 🔧 Development Installation

### Additional Development Dependencies

```bash
# Install development dependencies
uv sync --dev

# Install pre-commit hooks
pre-commit install

# Install testing tools
uv add --dev pytest pytest-cov pytest-mock black flake8 mypy

# Set up IDE integration (VS Code)
code .
# Install Python extension and configure interpreter
```

### Development Environment Variables

Add to your `.env` for development:

```env
# Development settings
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG
RELOAD_ON_CHANGE=true

# Test email (use mailtrap, ethereal, etc.)
SMTP_SERVER=smtp.mailtrap.io
SMTP_PORT=2525
SMTP_USERNAME=your-mailtrap-username
SMTP_PASSWORD=your-mailtrap-password
```

## 📚 Next Steps

After successful installation:

1. **Review Configuration Guide**: [docs/configuration.md](configuration.md)
2. **Read User Manual**: [docs/user_guide.md](user_guide.md)
3. **Handler Documentation**: [docs/handlers/](handlers/)
4. **API Reference**: [docs/api.md](api.md)
5. **Deployment Guide**: [docs/deployment.md](deployment.md)

## 🆘 Getting Help

- **Documentation**: Check the `docs/` directory
- **GitHub Issues**: Report installation problems
- **Email Support**: admin@yourcompany.com
- **Community**: Join our Slack/Discord channel

---

**Installation verified on:**
- Windows 11 with Python 3.11.7
- Ubuntu 22.04 with Python 3.11.5
- macOS Sonoma with Python 3.11.6

**Last Updated**: January 2025