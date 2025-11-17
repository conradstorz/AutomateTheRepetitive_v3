# Configuration Guide - AutomateTheRepetitive v3

## 📋 Overview

ATR v3 uses a flexible, environment-based configuration system that supports:
- Environment variables for production security
- Local `.env` files for development
- Configuration validation and error reporting
- Runtime configuration updates for select settings

## 🔧 Configuration Structure

### Configuration Hierarchy

1. **Environment Variables** (highest priority)
2. **Local `.env` file** (development/testing)
3. **System defaults** (fallback values)

### Configuration Files

```
config/
├── .env.example          # Template with all available options
├── .env                  # Your local configuration (not in git)
├── production.env        # Production-specific settings
├── development.env       # Development-specific settings
└── settings.schema.json  # Configuration validation schema
```

## ⚙️ Core Configuration

### Environment Setup

Copy the example configuration:

```bash
cp config/.env.example config/.env
```

Edit `config/.env` with your settings:

```env
#==============================================================================
# ATR V3 CONFIGURATION
#==============================================================================

#------------------------------------------------------------------------------
# ENVIRONMENT SETTINGS
#------------------------------------------------------------------------------
ENVIRONMENT=production          # Options: production, development, testing
DEBUG=false                    # Enable debug logging and features
LOG_LEVEL=INFO                 # Options: DEBUG, INFO, WARNING, ERROR, CRITICAL

#------------------------------------------------------------------------------
# EMAIL CONFIGURATION (REQUIRED)
#------------------------------------------------------------------------------
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=true
SMTP_USERNAME=your-email@domain.com
SMTP_PASSWORD=your-app-password
SMTP_TIMEOUT=30

# IMAP Configuration (for email fetching)
IMAP_SERVER=imap.gmail.com
IMAP_PORT=993
IMAP_USE_SSL=true
IMAP_USERNAME=your-email@domain.com  # Usually same as SMTP_USERNAME
IMAP_PASSWORD=your-app-password      # Usually same as SMTP_PASSWORD

#------------------------------------------------------------------------------
# DIRECTORY PATHS (REQUIRED)
#------------------------------------------------------------------------------
DOWNLOADS_DIRECTORY=./downloads      # Where incoming files are monitored
ARCHIVE_DIRECTORY=./archive         # Where processed files are stored
LOG_DIRECTORY=./logs               # Log file location
TEMP_DIRECTORY=./temp              # Temporary processing files
OUTPUT_DIRECTORY=./output          # Generated reports and PDFs

#------------------------------------------------------------------------------
# NOTIFICATION SETTINGS
#------------------------------------------------------------------------------
NOTIFICATION_EMAILS=admin@company.com,manager@company.com
ERROR_NOTIFICATIONS=true
SUCCESS_NOTIFICATIONS=false
DAILY_SUMMARY=true
WEEKLY_REPORT=true

#------------------------------------------------------------------------------
# PROCESSING SETTINGS
#------------------------------------------------------------------------------
MAX_WORKERS=4                      # Parallel processing threads
PROCESSING_TIMEOUT=300             # Seconds before timing out a file
FILE_SIZE_LIMIT=100MB              # Maximum file size to process
RETRY_ATTEMPTS=3                   # Number of retry attempts for failed files
RETRY_DELAY=60                     # Seconds between retries

#------------------------------------------------------------------------------
# PRINTING CONFIGURATION (OPTIONAL)
#------------------------------------------------------------------------------
PRINTER_ENABLED=true
DEFAULT_PRINTER=HP LaserJet Pro
PRINT_TO_PDF=true                  # Also save as PDF
PDF_OUTPUT_DIR=./output
PRINT_METHOD=chrome                # Options: chrome, weasyprint, system

#------------------------------------------------------------------------------
# SECURITY SETTINGS
#------------------------------------------------------------------------------
ENABLE_FILE_VALIDATION=true        # Validate file types and content
QUARANTINE_SUSPICIOUS=true         # Move suspicious files to quarantine
MAX_EMAIL_SIZE=25MB               # Maximum email attachment size
ALLOWED_FILE_TYPES=csv,xlsx,pdf,txt,html
```

## 📧 Email Configuration Details

### Gmail Setup

1. **Enable 2-Factor Authentication**
2. **Generate App Password**:
   - Google Account → Security → 2-Step Verification → App passwords
   - Select "Mail" and generate password

```env
# Gmail Configuration
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=true
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=abcd-efgh-ijkl-mnop    # 16-character app password

IMAP_SERVER=imap.gmail.com
IMAP_PORT=993
IMAP_USE_SSL=true
```

### Microsoft 365/Outlook

```env
# Microsoft 365 Configuration
SMTP_SERVER=smtp-mail.outlook.com
SMTP_PORT=587
SMTP_USE_TLS=true
SMTP_USERNAME=your-email@outlook.com
SMTP_PASSWORD=your-app-password

IMAP_SERVER=outlook.office365.com
IMAP_PORT=993
IMAP_USE_SSL=true
```

### Corporate Email Server

```env
# Corporate SMTP Configuration
SMTP_SERVER=mail.yourcompany.com
SMTP_PORT=587                      # Common ports: 25, 465, 587
SMTP_USE_TLS=true                  # or SMTP_USE_SSL=true for port 465
SMTP_USERNAME=username             # May be full email or just username
SMTP_PASSWORD=password
SMTP_AUTH_METHOD=login             # Options: login, plain, cram-md5

# Corporate IMAP Configuration
IMAP_SERVER=mail.yourcompany.com
IMAP_PORT=993                      # or 143 for non-SSL
IMAP_USE_SSL=true
```

### Email Testing

Test your email configuration:

```bash
# Test SMTP connection
uv run python -c "
import os
import sys
sys.path.append('src')
from libraries.email_notifier import EmailNotifier

notifier = EmailNotifier()
result = notifier.test_connection()
print('✅ Email configuration valid!' if result else '❌ Email configuration failed!')
"
```

## 📁 Directory Configuration

### Directory Structure Setup

Create and configure directories with proper permissions:

```bash
# Create directories
mkdir -p downloads archive logs temp output

# Set permissions (Linux/macOS)
chmod 755 downloads archive logs temp output
chmod 644 config/.env

# Windows: Use File Explorer to set permissions
```

### Directory Purposes

| Directory | Purpose | Auto-Created | Permissions |
|-----------|---------|--------------|-------------|
| `downloads` | Incoming files to process | Yes | Read/Write |
| `archive` | Processed files backup | Yes | Read/Write |
| `logs` | Application log files | Yes | Read/Write |
| `temp` | Temporary processing files | Yes | Read/Write |
| `output` | Generated reports and PDFs | Yes | Read/Write |
| `quarantine` | Suspicious/failed files | Yes | Read/Write |

### Advanced Directory Settings

```env
# Advanced Directory Configuration
DOWNLOADS_DIRECTORY=/shared/atr/incoming
ARCHIVE_DIRECTORY=/shared/atr/archive
LOG_DIRECTORY=/var/log/atr
TEMP_DIRECTORY=/tmp/atr
OUTPUT_DIRECTORY=/shared/atr/reports

# Directory monitoring settings
WATCH_SUBDIRECTORIES=true         # Monitor subdirectories
DELETE_AFTER_ARCHIVE=false        # Keep files in downloads after archiving
ARCHIVE_RETENTION_DAYS=90         # Delete archived files after N days
LOG_RETENTION_DAYS=30             # Delete old log files

# File naming patterns
ARCHIVE_DATE_FORMAT=%Y-%m-%d      # Date format in archived filenames
LOG_FILE_FORMAT=atr_%Y-%m-%d.log  # Log file naming pattern
```

## 🖨️ Printing Configuration

### PDF-Only Mode (Recommended)

```env
# PDF-only configuration (safest for production)
PRINTER_ENABLED=false
PRINT_TO_PDF=true
PDF_OUTPUT_DIR=./output
PDF_FILENAME_FORMAT=report_%Y%m%d_%H%M%S.pdf
```

### Physical Printer Setup

#### Windows

```env
# Windows printer configuration
PRINTER_ENABLED=true
DEFAULT_PRINTER=HP LaserJet Pro M404dn  # Use exact name from Windows
PRINT_TO_PDF=true                       # Also save PDF copy
PRINT_ORIENTATION=portrait              # Options: portrait, landscape
PRINT_DUPLEX=true                       # Two-sided printing
PRINT_COLOR=false                       # Monochrome printing
```

Find printer names on Windows:

```powershell
# PowerShell command to list printers
Get-Printer | Select-Object Name, DriverName, PortName
```

#### macOS/Linux

```env
# Unix printer configuration
DEFAULT_PRINTER=HP_LaserJet_Pro_M404dn
PRINT_COMMAND=lpr                       # Print command (lpr, lp)
PRINT_OPTIONS=-o sides=two-sided-long-edge
```

Find printer names on Unix:

```bash
# List available printers
lpstat -p
lpadmin -x  # List all configured printers
```

### PDF Conversion Methods

```env
# PDF generation methods (in order of preference)
PRINT_METHOD=chrome                     # Use Chrome for PDF conversion
# PRINT_METHOD=weasyprint               # Use WeasyPrint library
# PRINT_METHOD=system                   # Use system print-to-PDF

# Chrome-specific settings
CHROME_PATH=auto                        # Auto-detect or specify path
CHROME_ARGS=--headless,--disable-gpu,--no-sandbox
PDF_PAGE_SIZE=A4                        # Options: A4, Letter, Legal
PDF_MARGINS=1in                         # Margin size
```

## 🔐 Security Configuration

### File Security

```env
# File validation and security
ENABLE_FILE_VALIDATION=true
QUARANTINE_SUSPICIOUS=true
ALLOWED_FILE_TYPES=csv,xlsx,pdf,txt,html
ALLOWED_MIME_TYPES=text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
MAX_FILE_SIZE=100MB
SCAN_FOR_MACROS=true                    # Scan Excel files for macros
VIRUS_SCAN=false                        # Enable if antivirus API available

# File naming restrictions
FORBIDDEN_PATTERNS=..,\\,/,<,>,|,:,*,?  # Forbidden filename characters
NORMALIZE_FILENAMES=true                 # Convert to safe filenames
```

### Email Security

```env
# Email security settings
MAX_EMAIL_SIZE=25MB
STRIP_ATTACHMENTS=false                 # Remove attachments before forwarding
ENCRYPT_REPORTS=false                   # PGP encryption for reports
ALLOWED_SENDERS=@yourcompany.com        # Restrict email sources
QUARANTINE_UNKNOWN_SENDERS=true        # Quarantine emails from unknown senders

# Authentication security
SMTP_AUTH_TIMEOUT=30
IMAP_AUTH_TIMEOUT=30
RETRY_AUTH_FAILURES=3
LOCKOUT_AFTER_FAILURES=5
```

### Data Privacy

```env
# Data handling and privacy
MASK_SENSITIVE_DATA=true               # Mask SSN, account numbers in logs
LOG_EMAIL_CONTENT=false                # Don't log email content
GDPR_COMPLIANCE=true                   # Enable GDPR compliance features
DATA_RETENTION_DAYS=2555               # 7 years retention (2555 days)
ANONYMIZE_OLD_DATA=true                # Anonymize data after retention period
```

## 📊 Monitoring and Logging

### Logging Configuration

```env
# Logging settings
LOG_LEVEL=INFO                         # DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_FORMAT=json                        # Options: json, text, structured
LOG_ROTATION=daily                     # Options: daily, weekly, size-based
LOG_MAX_SIZE=100MB                     # For size-based rotation
LOG_BACKUP_COUNT=30                    # Number of backup files to keep

# Specific logger levels
EMAIL_LOG_LEVEL=INFO
HANDLER_LOG_LEVEL=INFO
SYSTEM_LOG_LEVEL=WARNING
SECURITY_LOG_LEVEL=ERROR

# Log destinations
LOG_TO_FILE=true
LOG_TO_CONSOLE=true
LOG_TO_SYSLOG=false                    # Linux/Unix syslog integration
SYSLOG_HOST=localhost
SYSLOG_PORT=514
```

### Performance Monitoring

```env
# Performance monitoring
ENABLE_METRICS=true
METRICS_INTERVAL=60                    # Seconds between metrics collection
METRICS_RETENTION_HOURS=168            # 7 days of metrics
PERFORMANCE_ALERTS=true
CPU_ALERT_THRESHOLD=80                 # Percent CPU usage alert
MEMORY_ALERT_THRESHOLD=80              # Percent memory usage alert
DISK_ALERT_THRESHOLD=90                # Percent disk usage alert

# Health checks
HEALTH_CHECK_INTERVAL=300              # 5 minutes between health checks
HEALTH_CHECK_TIMEOUT=30                # Health check timeout
HEALTH_CHECK_URL=http://localhost:8080/health  # External health check endpoint
```

### Alerting Configuration

```env
# Alert settings
ALERT_EMAIL_ENABLED=true
ALERT_WEBHOOK_ENABLED=false
ALERT_SLACK_ENABLED=false

# Alert thresholds
ALERT_ON_FAILURE_COUNT=3               # Alert after N consecutive failures
ALERT_ON_HIGH_CPU=80                   # CPU usage percentage
ALERT_ON_HIGH_MEMORY=80                # Memory usage percentage
ALERT_ON_DISK_FULL=90                  # Disk usage percentage
ALERT_ON_QUEUE_BACKUP=50               # Files waiting in queue

# Alert destinations
ALERT_EMAIL_TO=admin@company.com,ops@company.com
WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
SLACK_CHANNEL=#alerts
```

## 🔄 Handler-Specific Configuration

### Handler Registry

```env
# Handler discovery and registration
HANDLER_AUTO_DISCOVERY=true
HANDLER_DIRECTORY=src/handlers
HANDLER_PATTERN=Handler_*.py
DISABLED_HANDLERS=Handler_old_format.py  # Comma-separated list

# Handler execution settings
HANDLER_TIMEOUT=600                    # 10 minutes max per handler
HANDLER_PARALLEL=true                  # Allow parallel handler execution
MAX_CONCURRENT_HANDLERS=4              # Maximum handlers running simultaneously
```

### Individual Handler Settings

#### Process Simple Enhanced

```env
# Handler_process_simple_enhanced settings
SIMPLE_COMMISSION_RATE=0.35            # Default commission rate
SIMPLE_MIN_AMOUNT=1.00                 # Minimum transaction amount
SIMPLE_GENERATE_CHARTS=true            # Include charts in reports
SIMPLE_EMAIL_TEMPLATE=transaction_summary
```

#### Credit Card Enhanced

```env
# Handler_creditcard_csv_enhanced settings
CC_AUTO_CATEGORIZATION=true            # Automatic transaction categorization
CC_CATEGORY_CONFIDENCE=0.80            # Minimum confidence for auto-categorization
CC_MANUAL_REVIEW_THRESHOLD=1000.00     # Amount requiring manual review
CC_INCLUDE_MERCHANT_ANALYSIS=true      # Include merchant analysis in reports
```

#### Monthly Revenue Enhanced

```env
# Handler_monthly_revenue_enhanced settings
REVENUE_FISCAL_YEAR_START=1            # Fiscal year start month (1=Jan, 4=Apr)
REVENUE_INCLUDE_PROJECTIONS=true       # Include revenue projections
REVENUE_COMPARISON_MONTHS=12           # Months of historical comparison
REVENUE_ALERT_VARIANCE=15              # Alert if variance > 15%
```

#### PAI Float Report

```env
# Handler_PAI_float_report settings
FLOAT_VARIANCE_THRESHOLD=100.00        # Alert threshold for float variance
FLOAT_RECONCILIATION_AUTO=true         # Automatic reconciliation attempts
FLOAT_HISTORICAL_ANALYSIS=true         # Include historical trend analysis
FLOAT_GENERATE_PREDICTIONS=false       # Generate float predictions
```

#### HTML Printer

```env
# Handler_float_report_html_printer settings
HTML_PRINT_IMMEDIATE=true              # Print immediately after processing
HTML_PRINT_COPIES=1                    # Number of copies to print
HTML_PRINT_COLLATE=true                # Collate multiple pages
HTML_DELETE_AFTER_PRINT=false          # Keep HTML files after printing
```

## 🧪 Testing Configuration

### Test Environment

Create a separate test configuration:

```bash
# Copy to test configuration
cp config/.env.example config/test.env
```

Edit test-specific settings:

```env
# Test environment settings
ENVIRONMENT=testing
DEBUG=true
LOG_LEVEL=DEBUG

# Test email (use email testing service)
SMTP_SERVER=smtp.ethereal.email
SMTP_PORT=587
SMTP_USERNAME=test-user@ethereal.email
SMTP_PASSWORD=test-password

# Test directories
DOWNLOADS_DIRECTORY=./test_data/downloads
ARCHIVE_DIRECTORY=./test_data/archive
OUTPUT_DIRECTORY=./test_data/output

# Disable printing in tests
PRINTER_ENABLED=false
PRINT_TO_PDF=false

# Fast processing for tests
PROCESSING_TIMEOUT=30
MAX_WORKERS=1
RETRY_ATTEMPTS=1
```

### Development Configuration

```env
# Development environment
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG
RELOAD_ON_CHANGE=true                  # Hot reload for development

# Development email (local testing)
SMTP_SERVER=localhost
SMTP_PORT=1025                         # Local SMTP server (mailhog, etc.)
SMTP_USE_TLS=false

# Development features
ENABLE_DEBUG_ENDPOINTS=true            # Debug API endpoints
MOCK_EXTERNAL_SERVICES=true            # Mock email, printing, etc.
SAVE_DEBUG_FILES=true                  # Save intermediate processing files
```

## ✅ Configuration Validation

### Automatic Validation

The system automatically validates configuration on startup:

```bash
# Validate configuration
uv run python -c "
from src.libraries.config_validator import validate_config
result = validate_config()
print('✅ Configuration valid!' if result.is_valid else f'❌ Configuration errors: {result.errors}')
"
```

### Manual Validation

Check specific configuration sections:

```bash
# Test email configuration
uv run python scripts/test_email_config.py

# Test directory permissions
uv run python scripts/test_directory_config.py

# Test printer configuration
uv run python scripts/test_printer_config.py

# Full system check
uv run python scripts/system_check.py
```

### Configuration Schema

The system uses a JSON schema for validation:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "ATR v3 Configuration Schema",
  "type": "object",
  "required": ["SMTP_SERVER", "SMTP_USERNAME", "DOWNLOADS_DIRECTORY"],
  "properties": {
    "ENVIRONMENT": {
      "type": "string",
      "enum": ["production", "development", "testing"]
    },
    "SMTP_SERVER": {
      "type": "string",
      "format": "hostname"
    },
    "SMTP_PORT": {
      "type": "integer",
      "minimum": 1,
      "maximum": 65535
    }
  }
}
```

## 🔧 Runtime Configuration Updates

### Safe Runtime Updates

Some settings can be updated without restart:

```python
from src.libraries.config_manager import ConfigManager

config = ConfigManager()

# Safe to update at runtime
config.update('LOG_LEVEL', 'DEBUG')
config.update('MAX_WORKERS', 6)
config.update('PROCESSING_TIMEOUT', 600)

# Requires restart
# config.update('SMTP_SERVER', 'new-server.com')  # Don't do this!
```

### Configuration Reload

```bash
# Send HUP signal to reload configuration (Linux/macOS)
kill -HUP $(pgrep -f "main.py")

# Or use the admin interface
curl -X POST http://localhost:8080/admin/reload-config
```

## 🆘 Configuration Troubleshooting

### Common Issues

1. **Email Authentication Failures**
   ```bash
   # Debug email connectivity
   telnet smtp.gmail.com 587
   # Should connect successfully
   ```

2. **Directory Permission Issues**
   ```bash
   # Fix permissions
   chmod -R 755 downloads archive logs temp output
   chown -R $USER:$USER .
   ```

3. **Environment Variable Not Loading**
   ```bash
   # Check if .env file is in correct location
   ls -la config/.env
   
   # Verify environment loading
   uv run python -c "
   import os
   from dotenv import load_dotenv
   load_dotenv('config/.env')
   print('SMTP_SERVER:', os.getenv('SMTP_SERVER'))
   "
   ```

4. **Invalid Configuration Values**
   ```bash
   # Run configuration validation
   uv run python scripts/validate_config.py --verbose
   ```

### Configuration Backup

Regularly backup your configuration:

```bash
# Create configuration backup
cp config/.env config/.env.backup.$(date +%Y%m%d)

# Encrypt sensitive backup
gpg -c config/.env.backup.$(date +%Y%m%d)
rm config/.env.backup.$(date +%Y%m%d)
```

---

**Last Updated**: January 2025  
**Configuration Version**: 3.0.0