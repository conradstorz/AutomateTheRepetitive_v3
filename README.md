# AutomateTheRepetitive v3

A modernized, production-ready financial data processing and automation system designed to handle ATM operations, revenue reporting, and commission calculations with email delivery and comprehensive monitoring.

## 🚀 Overview

AutomateTheRepetitive v3 represents a complete architectural overhaul of the original financial automation system, featuring:

- **Enhanced Handler Architecture**: Modern, email-enabled handlers that replace legacy print-based workflows
- **Orchestration System**: Intelligent file monitoring and processing engine with health monitoring
- **Production-Ready Structure**: Clean separation of concerns with standardized interfaces
- **Email Integration**: Professional HTML and Excel report generation with automated delivery
- **Comprehensive Logging**: Full audit trails and monitoring capabilities
- **Cross-Platform Printing**: Advanced PDF conversion and printer management system

## 📋 Features

### Core Functionality
- **ATM Transaction Processing**: Enhanced terminal transaction analysis with commission calculations
- **Revenue Reporting**: Automated monthly revenue compilation with business intelligence metrics
- **Float Management**: PAI float report processing with variance analysis
- **Credit Card Processing**: Transaction categorization and financial reporting
- **HTML Report Generation**: Direct printing capability with PDF conversion
- **Email Notifications**: Professional report delivery with Excel attachments

### System Capabilities
- **File Monitoring**: Real-time directory watching for new data files
- **Handler Registry**: Dynamic handler discovery and registration
- **Processing Engine**: Queue-based processing with error handling and retry logic
- **Health Monitoring**: System health checks and performance metrics
- **Configuration Management**: Environment-based settings with validation
- **Cross-Platform Support**: Windows, macOS, and Linux compatibility

## 🏗️ Architecture

```
AutomateTheRepetitive-v3/
├── src/
│   ├── handlers/                    # Enhanced processing handlers
│   │   ├── Handler_process_simple_enhanced.py
│   │   ├── Handler_creditcard_csv_enhanced.py
│   │   ├── Handler_monthly_revenue_enhanced.py
│   │   ├── Handler_PAI_float_report.py
│   │   └── Handler_float_report_html_printer.py
│   └── libraries/                   # Core system libraries
│       ├── enhanced_base_handler.py           # Base handler framework
│       ├── standardized_handler_interface.py # Handler interface definition
│       ├── generic_print_functions.py        # Cross-platform printing
│       ├── generic_excel_functions.py        # Excel report generation
│       ├── FetchEmailClassModularized.py     # Email processing
│       ├── directory_watcher.py              # File monitoring
│       └── [additional utilities...]
├── config/                         # Configuration files
│   └── .env.example                # Environment template
├── docs/                          # Documentation
├── tests/                         # Test suite
├── main.py                        # Orchestration system
└── pyproject.toml                 # Dependencies and metadata
```

## 📦 Installation

### Prerequisites
- Python 3.11 or higher
- [uv](https://github.com/astral-sh/uv) package manager
- Chrome browser (for PDF conversion)
- Email server access (SMTP/IMAP)

### Quick Start

1. **Clone the repository**:
   ```bash
   git clone [repository-url]
   cd AutomateTheRepetitive-v3
   ```

2. **Install dependencies**:
   ```bash
   uv sync
   ```

3. **Configure environment**:
   ```bash
   cp config/.env.example config/.env
   # Edit config/.env with your settings
   ```

4. **Run the system**:
   ```bash
   uv run main.py
   ```

## ⚙️ Configuration

### Environment Variables

The system uses environment-based configuration for security and flexibility. Copy `config/.env.example` to `config/.env` and configure:

```env
# Email Configuration
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@domain.com
SMTP_PASSWORD=your-app-password
IMAP_SERVER=imap.gmail.com

# System Settings
DOWNLOADS_DIRECTORY=./downloads
ARCHIVE_DIRECTORY=./archive
LOG_LEVEL=INFO
ENVIRONMENT=production

# Printer Configuration (optional)
DEFAULT_PRINTER=HP LaserJet Pro
PRINT_TO_PDF=true
PDF_OUTPUT_DIR=./output

# Notification Settings
NOTIFICATION_EMAILS=admin@company.com,manager@company.com
ERROR_NOTIFICATIONS=true
```

### Handler Configuration

Each handler can be individually configured through environment variables or configuration files. See individual handler documentation for specific settings.

## 🔧 Usage

### Starting the System

The main orchestration system monitors specified directories and processes files automatically:

```bash
# Start with default configuration
uv run main.py

# Start with custom configuration
uv run main.py --config custom_config.env

# Start in verbose mode
uv run main.py --verbose

# Run specific handler
uv run main.py --handler Handler_process_simple_enhanced
```

### Processing Files

1. **Place files in monitored directory** (default: `./downloads`)
2. **System automatically detects and processes files**
3. **Handlers generate reports and send emails**
4. **Processed files are archived**
5. **Logs and monitoring data are updated**

### Manual Processing

For one-off processing or testing:

```python
from src.libraries.enhanced_base_handler import EnhancedBaseHandler
from src.handlers.Handler_process_simple_enhanced import Handler_process_simple_enhanced

handler = Handler_process_simple_enhanced()
result = handler.process_file("path/to/your/file.csv")
print(f"Processing result: {result}")
```

## 📊 Monitoring and Logging

### Health Monitoring

The system includes comprehensive health monitoring:

- **File Processing Metrics**: Success/failure rates, processing times
- **Email Delivery Status**: Successful sends, delivery confirmations
- **System Performance**: Memory usage, CPU utilization
- **Error Tracking**: Categorized error logging and alerting

### Log Management

Logs are organized by component and severity:

```
logs/
├── app.log                    # Main application log
├── file_processing_YYYY-MM-DD.log   # Daily processing logs
├── email_YYYY-MM-DD.log      # Email delivery logs
└── errors.log                # Error aggregation
```

### Dashboard Access

Access the monitoring dashboard (if enabled):
```
http://localhost:8080/dashboard
```

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Run all tests
uv run pytest

# Run specific test categories
uv run pytest tests/handlers/
uv run pytest tests/integration/

# Run with coverage
uv run pytest --cov=src/

# Run performance tests
uv run pytest tests/performance/
```

## 🚀 Deployment

### Production Deployment

1. **Prepare environment**:
   ```bash
   # Set production environment
   export ENVIRONMENT=production
   
   # Configure secure secrets management
   # (Use Azure Key Vault, AWS Secrets Manager, etc.)
   ```

2. **Set up service**:
   ```bash
   # Create systemd service (Linux)
   sudo cp deployment/atr-v3.service /etc/systemd/system/
   sudo systemctl enable atr-v3
   sudo systemctl start atr-v3
   
   # Or use Docker
   docker build -t atr-v3 .
   docker run -d --name atr-v3 -v /path/to/data:/app/data atr-v3
   ```

3. **Configure monitoring**:
   - Set up log aggregation (ELK Stack, Splunk, etc.)
   - Configure alerting (PagerDuty, Slack, etc.)
   - Set up health checks and uptime monitoring

### Scaling

For high-volume environments:
- **Horizontal Scaling**: Deploy multiple instances with load balancing
- **Vertical Scaling**: Increase CPU/memory resources
- **Queue Management**: Implement Redis/RabbitMQ for processing queues
- **Database Integration**: Use PostgreSQL/MongoDB for audit trails

## 📚 Handler Documentation

### Enhanced Handlers

Each enhanced handler follows the standardized interface and includes:

1. **Handler_process_simple_enhanced**: Terminal transaction processing with commission calculations
2. **Handler_creditcard_csv_enhanced**: Credit card transaction analysis and reporting
3. **Handler_monthly_revenue_enhanced**: Comprehensive revenue compilation and business metrics
4. **Handler_PAI_float_report**: Float variance analysis and reconciliation
5. **Handler_float_report_html_printer**: Direct HTML report printing with PDF conversion

For detailed handler documentation, see:
- [Handler Development Guide](docs/handler_development.md)
- [API Documentation](docs/api.md)
- [Configuration Reference](docs/configuration.md)

## 🔧 Development

### Contributing

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/new-handler`
3. **Follow coding standards**: Use black, flake8, mypy
4. **Write tests**: Maintain >90% test coverage
5. **Update documentation**: Include docstrings and README updates
6. **Submit pull request**: Include description and test results

### Development Setup

```bash
# Install development dependencies
uv sync --dev

# Set up pre-commit hooks
pre-commit install

# Run development server with hot reload
uv run python main.py --debug --reload
```

### Creating New Handlers

Use the handler template generator:

```bash
uv run python scripts/create_handler.py --name MyNewHandler --type csv
```

This creates a new handler following the enhanced pattern with all required methods and documentation.

## 🆘 Troubleshooting

### Common Issues

1. **Email Authentication Errors**:
   - Verify SMTP settings and credentials
   - Enable "Less Secure Apps" or use App Passwords
   - Check firewall and network connectivity

2. **File Processing Failures**:
   - Verify file format and structure
   - Check file permissions and accessibility
   - Review handler-specific requirements

3. **PDF Generation Issues**:
   - Ensure Chrome is installed and accessible
   - Install WeasyPrint dependencies if using alternative
   - Verify HTML template validity

4. **Performance Issues**:
   - Monitor system resources (CPU, memory, disk)
   - Check log file sizes and rotation
   - Optimize handler processing logic

### Getting Help

- **Documentation**: Check the `docs/` directory for detailed guides
- **Logs**: Review application logs for error details
- **GitHub Issues**: Report bugs and feature requests
- **Support**: Contact the development team for assistance

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Original AutomateTheRepetitive project contributors
- Python community for excellent libraries and tools
- Financial industry professionals for requirements and testing

---

**Version**: 3.0.0  
**Last Updated**: January 2025  
**Compatibility**: Python 3.11+, Windows/macOS/Linux