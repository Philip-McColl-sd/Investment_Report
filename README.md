# Investment Report Generator

A Python application that automatically generates and sends investment reports via WhatsApp using data from the Fintual API.

## Features

- 📊 **Investment Data Integration**: Connects to Fintual API to fetch real-time investment data
- 📱 **WhatsApp Messaging**: Sends reports via WhatsApp using CallMeBot, Twilio, or WhatsApp Business API
- 📈 **Report Generation**: Creates detailed investment reports with performance analysis
- ⏰ **Scheduling**: Supports periodic report generation (daily, weekly, monthly)
- 📊 **Visualizations**: Generates charts and graphs for better data presentation
- 🔧 **Configurable**: Flexible configuration via environment variables or JSON files

## Project Structure

```
InvestmentReport/
├── src/
│   ├── main.py                 # Main application entry point
│   ├── api/
│   │   ├── __init__.py
│   │   └── fintual_client.py   # Fintual API client
│   ├── messaging/
│   │   ├── __init__.py
│   │   └── whatsapp_sender.py  # WhatsApp message sender
│   ├── reports/
│   │   ├── __init__.py
│   │   └── report_generator.py # Report generation logic
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py         # Configuration management
│   └── utils/
│       ├── __init__.py
│       └── scheduler.py        # Task scheduling
├── tests/                      # Test files
├── docs/                       # Documentation
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd InvestmentReport
   ```

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

### WhatsApp Setup (CallMeBot - Recommended)

CallMeBot is the easiest way to send WhatsApp messages without complex API setup:

1. **Add CallMeBot to your WhatsApp contacts**: +34 644 59 71 67
2. **Send a message** to get your API key: Send "I allow callmebot to send me messages" to the number
3. **Get your API key**: CallMeBot will reply with your unique API key
4. **Add to config**: Use this API key in your `.env` file

**Pros:**
- ✅ No signup required
- ✅ Free to use
- ✅ Simple setup
- ✅ Works immediately

**Cons:**
- ❌ Rate limited (not for high-volume usage)
- ❌ Text messages only
- ❌ Dependent on third-party service

### Alternative: Twilio Setup

If you need more features or higher volume:

1. **Sign up at Twilio**: https://www.twilio.com
2. **Get WhatsApp sandbox access** or approved number
3. **Get credentials**: Account SID, Auth Token, and WhatsApp number

### Alternative: WhatsApp Business API

For enterprise use:
1. **Meta Business Account**: https://business.facebook.com
2. **Apply for WhatsApp Business API access**
3. **Get API credentials**

### Environment Variables

Create a `.env` file with the following variables:

```env
# Fintual API
FINTUAL_TOKEN=your_fintual_token_here

# WhatsApp (CallMeBot - Recommended)
WHATSAPP_PROVIDER=callmebot
CALLMEBOT_API_KEY=your_callmebot_api_key

# Or Twilio (alternative)
# WHATSAPP_PROVIDER=twilio
# TWILIO_ACCOUNT_SID=your_twilio_account_sid
# TWILIO_AUTH_TOKEN=your_twilio_auth_token
# TWILIO_FROM_NUMBER=+1234567890

# Or WhatsApp Business API (alternative)
# WHATSAPP_PROVIDER=whatsapp_business
# WHATSAPP_BUSINESS_API_URL=https://graph.facebook.com/v17.0/your_phone_number_id
# WHATSAPP_BUSINESS_API_TOKEN=your_whatsapp_business_api_token

# Database (optional)
DATABASE_URL=sqlite:///investment_reports.db

# Logging
LOG_LEVEL=INFO
```

### Configuration File (Alternative)

You can also use a JSON configuration file:

```json
{
  "fintual": {
    "token": "your_fintual_token_here"
  },
  "whatsapp": {
    "provider": "callmebot",
    "callmebot": {
      "api_key": "your_callmebot_api_key"
    }
  },
  "reports": {
    "default_format": "text"
  }
}
```

## Usage

### Command Line Interface

1. **Generate and send a single report**:
   ```bash
   python src/main.py --goal-id GOAL_ID --phone +1234567890 --period monthly
   ```

2. **Schedule periodic reports**:
   ```bash
   python src/main.py --goal-id GOAL_ID --phone +1234567890 --schedule --frequency daily
   ```

### Programmatic Usage

```python
from src.main import InvestmentReportApp

app = InvestmentReportApp()

# Generate and send a single report
success = await app.generate_and_send_report(
    goal_id="your_goal_id",
    phone_number="+1234567890",
    period="monthly"
)

# Schedule periodic reports
app.schedule_periodic_report(
    goal_id="your_goal_id",
    phone_number="+1234567890",
    schedule="weekly"
)
```

## Report Formats

The application supports multiple report formats:

- **Text**: Simple text message with key metrics
- **PDF**: Detailed PDF report (future enhancement)
- **Image**: Chart-based visual report (future enhancement)

### Sample Text Report

```
📊 Investment Report
📅 2024-01-15

🎯 Goal: My Retirement Fund

💰 Current Status:
• Current Value: $12,450.75
• Invested Amount: $10,000.00
• Profit/Loss: $2,450.75
• Return: 24.51%

📈 Performance:
• Monthly: 3.2%
• YTD: 24.51%
• Annual: 18.7%

💸 Recent Transactions:
➕ $500.00 - 2024-01-10
➕ $500.00 - 2023-12-10
```

## API Documentation

### Fintual API Integration

The application integrates with the Fintual API to fetch:
- Goal information and current values
- Performance history
- Deposit and withdrawal transactions
- Portfolio composition

### WhatsApp Integration

Supports three WhatsApp providers:
- **CallMeBot**: Easiest setup, perfect for personal use
- **Twilio**: Good for small-scale business usage
- **WhatsApp Business API**: Full features, best for production

## Scheduling

The scheduler supports various frequencies:
- `daily` - Every day at 9:00 AM
- `weekly` - Every Monday at 9:00 AM
- `monthly` - 1st of each month at 9:00 AM
- `quarterly` - January, April, July, October 1st at 9:00 AM
- `yearly` - January 1st at 9:00 AM
- Custom cron expressions

## Development

### Running Tests

```bash
pytest tests/
```

### Code Formatting

```bash
black src/
flake8 src/
```

### Type Checking

```bash
mypy src/
```

## Security Considerations

- Store API keys securely using environment variables
- Use encryption for sensitive configuration data
- Implement rate limiting for API requests
- Validate phone numbers before sending messages

## Troubleshooting

### Common Issues

1. **API Key Invalid**: Verify your Fintual API key is correct
2. **WhatsApp Messages Not Sending**: Check Twilio credentials and phone number format
3. **Scheduling Not Working**: Ensure the scheduler timezone is set correctly

### Logs

Check application logs for detailed error information:
```bash
tail -f logs/investment_reports.log
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.