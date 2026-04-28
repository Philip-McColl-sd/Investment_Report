"""
Application Settings
Manages configuration from environment variables and configuration files.
"""

import os
import logging
from typing import Optional
from dataclasses import dataclass
from pathlib import Path
import json


@dataclass
class DatabaseConfig:
    """Database configuration."""
    url: str = "sqlite:///investment_reports.db"
    echo: bool = False


@dataclass
class WhatsAppConfig:
    """WhatsApp configuration."""
    provider: str = "twilio"  # 'twilio' or 'whatsapp_business'
    account_sid: Optional[str] = None
    auth_token: Optional[str] = None
    from_number: Optional[str] = None
    business_api_url: Optional[str] = None
    business_api_token: Optional[str] = None


class Settings:
    """Application settings manager."""

    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize settings from environment variables and config file.

        Args:
            config_file: Path to configuration file (JSON format)
        """
        self._config = {}

        # Load from config file if provided
        if config_file and Path(config_file).exists():
            self._load_config_file(config_file)

        # Initialize settings
        self._init_settings()

    def _load_config_file(self, config_file: str):
        """Load configuration from JSON file."""
        try:
            with open(config_file, 'r') as f:
                self._config = json.load(f)
        except Exception as e:
            logging.error(f"Failed to load config file {config_file}: {str(e)}")

    def _init_settings(self):
        """Initialize all settings."""
        # Fintual API settings
        self.fintual_token = self._get_setting(
            "FINTUAL_TOKEN",
            "fintual.token",
            required=True
        )

        # WhatsApp settings
        self.whatsapp_config = WhatsAppConfig(
            provider=self._get_setting(
                "WHATSAPP_PROVIDER",
                "whatsapp.provider",
                default="callmebot"
            ),
            account_sid=self._get_setting(
                "TWILIO_ACCOUNT_SID",
                "whatsapp.twilio.account_sid"
            ),
            auth_token=self._get_setting(
                "TWILIO_AUTH_TOKEN",
                "whatsapp.twilio.auth_token"
            ),
            from_number=self._get_setting(
                "TWILIO_FROM_NUMBER",
                "whatsapp.twilio.from_number"
            ),
            business_api_url=self._get_setting(
                "WHATSAPP_BUSINESS_API_URL",
                "whatsapp.business_api.url"
            ),
            business_api_token=self._get_setting(
                "WHATSAPP_BUSINESS_API_TOKEN",
                "whatsapp.business_api.token"
            ),
            callmebot_api_key=self._get_setting(
                "CALLMEBOT_API_KEY",
                "whatsapp.callmebot.api_key"
            )
        )

        # Database settings
        self.database = DatabaseConfig(
            url=self._get_setting(
                "DATABASE_URL",
                "database.url",
                default="sqlite:///investment_reports.db"
            ),
            echo=self._get_setting(
                "DATABASE_ECHO",
                "database.echo",
                default=False,
                convert=bool
            )
        )

        # Logging settings
        self.log_level = self._get_setting(
            "LOG_LEVEL",
            "logging.level",
            default="INFO"
        )

        # Report settings
        self.default_report_format = self._get_setting(
            "DEFAULT_REPORT_FORMAT",
            "reports.default_format",
            default="text"
        )

        self.max_recipients_per_batch = self._get_setting(
            "MAX_RECIPIENTS_PER_BATCH",
            "reports.max_recipients_per_batch",
            default=10,
            convert=int
        )

        # Scheduler settings
        self.scheduler_timezone = self._get_setting(
            "SCHEDULER_TIMEZONE",
            "scheduler.timezone",
            default="UTC"
        )

        # Security settings
        self.encryption_key = self._get_setting(
            "ENCRYPTION_KEY",
            "security.encryption_key"
        )

        # Performance settings
        self.api_rate_limit = self._get_setting(
            "API_RATE_LIMIT",
            "performance.api_rate_limit",
            default=10,
            convert=int
        )

        self.cache_ttl_seconds = self._get_setting(
            "CACHE_TTL_SECONDS",
            "performance.cache_ttl",
            default=300,
            convert=int
        )

    def _get_setting(
        self,
        env_var: str,
        config_path: str,
        default: any = None,
        required: bool = False,
        convert: type = str
    ) -> any:
        """
        Get setting value from environment or config file.

        Args:
            env_var: Environment variable name
            config_path: Dot-notation path in config file
            default: Default value if not found
            required: Raise error if not found and no default
            convert: Type to convert the value to

        Returns:
            Setting value

        Raises:
            ValueError: If required setting is missing
        """
        # Check environment variable first
        value = os.getenv(env_var)

        # Check config file if not in environment
        if value is None:
            value = self._get_nested_config(config_path)

        # Use default if still not found
        if value is None:
            if required:
                raise ValueError(f"Required setting not found: {env_var}")
            value = default

        # Convert type if needed and value is not None
        if value is not None and convert != str:
            if convert == bool:
                value = str(value).lower() in ('true', '1', 'yes', 'on')
            else:
                value = convert(value)

        return value

    def _get_nested_config(self, path: str) -> any:
        """
        Get value from nested config dictionary using dot notation.

        Args:
            path: Dot-separated path (e.g., 'whatsapp.twilio.account_sid')

        Returns:
            Config value or None if not found
        """
        keys = path.split('.')
        value = self._config

        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return None

        return value

    def create_sample_config(self, output_file: str = "config.json") -> str:
        """
        Create a sample configuration file.

        Args:
            output_file: Output file path

        Returns:
            Path to created config file
        """
        sample_config = {
            "fintual": {
                "token": "your_fintual_token_here"
            },
            "whatsapp": {
                "provider": "callmebot",
                "callmebot": {
                    "api_key": "your_callmebot_api_key"
                },
                "twilio": {
                    "account_sid": "your_twilio_account_sid",
                    "auth_token": "your_twilio_auth_token",
                    "from_number": "+1234567890"
                },
                "business_api": {
                    "url": "https://graph.facebook.com/v17.0/your_phone_number_id",
                    "token": "your_whatsapp_business_api_token"
                }
            },
            "database": {
                "url": "sqlite:///investment_reports.db",
                "echo": False
            },
            "logging": {
                "level": "INFO"
            },
            "reports": {
                "default_format": "text",
                "max_recipients_per_batch": 10
            },
            "scheduler": {
                "timezone": "UTC"
            },
            "security": {
                "encryption_key": "generate_secure_key_here"
            },
            "performance": {
                "api_rate_limit": 10,
                "cache_ttl": 300
            }
        }

        try:
            with open(output_file, 'w') as f:
                json.dump(sample_config, f, indent=2)
            return output_file
        except Exception as e:
            raise Exception(f"Failed to create config file: {str(e)}")

    def validate_required_settings(self) -> List[str]:
        """
        Validate that all required settings are present.

        Returns:
            List of missing required settings
        """
        missing = []

        # Check Fintual token
        if not self.fintual_token:
            missing.append("FINTUAL_TOKEN")

        # Check WhatsApp configuration
        if self.whatsapp_config.provider == "twilio":
            if not self.whatsapp_config.account_sid:
                missing.append("TWILIO_ACCOUNT_SID")
            if not self.whatsapp_config.auth_token:
                missing.append("TWILIO_AUTH_TOKEN")
            if not self.whatsapp_config.from_number:
                missing.append("TWILIO_FROM_NUMBER")

        elif self.whatsapp_config.provider == "whatsapp_business":
            if not self.whatsapp_config.business_api_url:
                missing.append("WHATSAPP_BUSINESS_API_URL")
            if not self.whatsapp_config.business_api_token:
                missing.append("WHATSAPP_BUSINESS_API_TOKEN")

        elif self.whatsapp_config.provider == "callmebot":
            if not self.whatsapp_config.callmebot_api_key:
                missing.append("CALLMEBOT_API_KEY")

        return missing

    def __str__(self) -> str:
        """Return string representation of settings (without sensitive data)."""
        safe_settings = {
            "whatsapp_provider": self.whatsapp_config.provider,
            "database_url": self.database.url,
            "log_level": self.log_level,
            "default_report_format": self.default_report_format,
            "scheduler_timezone": self.scheduler_timezone,
            "api_rate_limit": self.api_rate_limit,
            "cache_ttl_seconds": self.cache_ttl_seconds
        }
        return json.dumps(safe_settings, indent=2)