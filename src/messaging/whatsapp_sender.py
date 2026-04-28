"""
WhatsApp Message Sender
Handles sending investment reports via WhatsApp using Twilio, WhatsApp Business API, or CallMeBot.
"""

import logging
import aiohttp
from typing import Dict, Optional, List
from dataclasses import dataclass
from datetime import datetime
import base64
import io


@dataclass
class WhatsAppConfig:
    """Configuration for WhatsApp messaging."""
    provider: str  # 'twilio', 'whatsapp_business', or 'callmebot'
    account_sid: Optional[str] = None  # For Twilio
    auth_token: Optional[str] = None  # For Twilio
    from_number: Optional[str] = None  # Sender's WhatsApp number
    business_api_url: Optional[str] = None  # For WhatsApp Business API
    business_api_token: Optional[str] = None  # For WhatsApp Business API
    callmebot_api_key: Optional[str] = None  # For CallMeBot


class WhatsAppSender:
    """Handles sending messages and reports via WhatsApp."""

    def __init__(self, config: WhatsAppConfig):
        """
        Initialize WhatsApp sender with configuration.

        Args:
            config: WhatsApp configuration object
        """
        self.config = config
        self.logger = logging.getLogger(__name__)

        if config.provider == 'twilio':
            self._init_twilio()
        elif config.provider == 'whatsapp_business':
            self._init_whatsapp_business()
        elif config.provider == 'callmebot':
            self._init_callmebot()
        else:
            raise ValueError(f"Unsupported provider: {config.provider}")

    def _init_twilio(self):
        """Initialize Twilio client for WhatsApp messaging."""
        from twilio.rest import Client
        self.client = Client(self.config.account_sid, self.config.auth_token)
        self.from_whatsapp = f"whatsapp:{self.config.from_number}"

    def _init_whatsapp_business(self):
        """Initialize WhatsApp Business API client."""
        self.api_url = self.config.business_api_url
        self.headers = {
            "Authorization": f"Bearer {self.config.business_api_token}",
            "Content-Type": "application/json"
        }

    def _init_callmebot(self):
        """Initialize CallMeBot client for WhatsApp messaging."""
        self.callmebot_api_key = self.config.callmebot_api_key
        self.callmebot_url = "https://api.callmebot.com/whatsapp.php"

    async def send_text_message(
        self,
        to_number: str,
        message: str
    ) -> bool:
        """
        Send a text message via WhatsApp.

        Args:
            to_number: Recipient's WhatsApp number
            message: Text message to send

        Returns:
            True if sent successfully, False otherwise
        """
        try:
            if self.config.provider == 'twilio':
                return await self._send_twilio_message(to_number, message)
            elif self.config.provider == 'whatsapp_business':
                return await self._send_whatsapp_business_message(to_number, message)
            elif self.config.provider == 'callmebot':
                return await self._send_callmebot_message(to_number, message)
            else:
                self.logger.error(f"Unknown provider: {self.config.provider}")
                return False

        except Exception as e:
            self.logger.error(f"Failed to send message: {str(e)}")
            return False

    async def _send_twilio_message(
        self,
        to_number: str,
        message: str,
        media_url: Optional[str] = None
    ) -> bool:
        """Send message using Twilio."""
        try:
            to_whatsapp = f"whatsapp:{to_number}"

            if media_url:
                msg = self.client.messages.create(
                    body=message,
                    from_=self.from_whatsapp,
                    to=to_whatsapp,
                    media_url=[media_url]
                )
            else:
                msg = self.client.messages.create(
                    body=message,
                    from_=self.from_whatsapp,
                    to=to_whatsapp
                )

            self.logger.info(f"Message sent successfully: {msg.sid}")
            return True

        except Exception as e:
            self.logger.error(f"Twilio send error: {str(e)}")
            return False

    async def _send_whatsapp_business_message(
        self,
        to_number: str,
        message: str,
        template: Optional[str] = None
    ) -> bool:
        """Send message using WhatsApp Business API."""
        try:
            payload = {
                "messaging_product": "whatsapp",
                "to": to_number,
                "type": "text",
                "text": {
                    "body": message
                }
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.api_url}/messages",
                    headers=self.headers,
                    json=payload
                ) as response:
                    if response.status == 200:
                        self.logger.info("Message sent via WhatsApp Business API")
                        return True
                    else:
                        error_text = await response.text()
                        self.logger.error(f"WhatsApp Business API error: {error_text}")
                        return False

        except Exception as e:
            self.logger.error(f"WhatsApp Business API send error: {str(e)}")
            return False

    async def _send_callmebot_message(
        self,
        to_number: str,
        message: str
    ) -> bool:
        """Send message using CallMeBot API."""
        try:
            # Clean phone number - remove any non-digits except +
            clean_number = ''.join(c for c in to_number if c.isdigit() or c == '+')
            if clean_number.startswith('+'):
                clean_number = clean_number[1:]  # Remove + for CallMeBot

            params = {
                "phone": clean_number,
                "text": message,
                "apikey": self.callmebot_api_key
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(
                    self.callmebot_url,
                    params=params
                ) as response:
                    response_text = await response.text()

                    if response.status == 200 and "Message queued" in response_text:
                        self.logger.info(f"Message sent via CallMeBot to {to_number}")
                        return True
                    else:
                        self.logger.error(f"CallMeBot error: {response_text}")
                        return False

        except Exception as e:
            self.logger.error(f"CallMeBot send error: {str(e)}")
            return False

    async def send_report(
        self,
        to_number: str,
        report: Dict,
        format_type: str = "text"
    ) -> bool:
        """
        Send an investment report via WhatsApp.

        Args:
            to_number: Recipient's WhatsApp number
            report: Report data dictionary
            format_type: Report format ('text', 'pdf', 'image')

        Returns:
            True if sent successfully, False otherwise
        """
        try:
            if format_type == "text":
                # Format report as text message
                message = self._format_report_as_text(report)
                return await self.send_text_message(to_number, message)

            elif format_type == "pdf":
                # Generate and send PDF report
                pdf_url = await self._generate_pdf_report(report)
                message = "📊 Your Investment Report is ready!"
                return await self._send_document(to_number, message, pdf_url)

            elif format_type == "image":
                # Generate and send report as image
                image_url = await self._generate_image_report(report)
                message = "📈 Your Investment Report"
                return await self._send_image(to_number, message, image_url)

            else:
                self.logger.error(f"Unsupported format type: {format_type}")
                return False

        except Exception as e:
            self.logger.error(f"Failed to send report: {str(e)}")
            return False

    def _format_report_as_text(self, report: Dict) -> str:
        """
        Format investment report as a text message.

        Args:
            report: Report data dictionary

        Returns:
            Formatted text message
        """
        message_lines = [
            "📊 *Investment Report*",
            f"📅 {report.get('date', datetime.now().strftime('%Y-%m-%d'))}",
            "",
            f"🎯 *Goal:* {report.get('goal_name', 'N/A')}",
            "",
            "💰 *Current Status:*",
            f"• Current Value: ${report.get('current_value', 0):,.2f}",
            f"• Invested Amount: ${report.get('invested_amount', 0):,.2f}",
            f"• Profit/Loss: ${report.get('profit_loss', 0):,.2f}",
            f"• Return: {report.get('return_percentage', 0):.2f}%",
            "",
            "📈 *Performance:*",
            f"• Monthly: {report.get('monthly_return', 0):.2f}%",
            f"• YTD: {report.get('ytd_return', 0):.2f}%",
            f"• Annual: {report.get('annual_return', 0):.2f}%",
        ]

        # Add recent transactions if available
        if report.get('recent_transactions'):
            message_lines.extend([
                "",
                "💸 *Recent Transactions:*"
            ])
            for tx in report['recent_transactions'][:3]:
                tx_type = "➕" if tx['type'] == 'deposit' else "➖"
                message_lines.append(
                    f"{tx_type} ${tx['amount']:,.2f} - {tx['date']}"
                )

        # Add recommendations if available
        if report.get('recommendations'):
            message_lines.extend([
                "",
                "💡 *Recommendations:*"
            ])
            for rec in report['recommendations']:
                message_lines.append(f"• {rec}")

        return "\n".join(message_lines)

    async def _send_document(
        self,
        to_number: str,
        caption: str,
        document_url: str
    ) -> bool:
        """Send a document via WhatsApp."""
        if self.config.provider == 'twilio':
            return await self._send_twilio_message(to_number, caption, document_url)
        else:
            # Implement document sending for WhatsApp Business API
            payload = {
                "messaging_product": "whatsapp",
                "to": to_number,
                "type": "document",
                "document": {
                    "link": document_url,
                    "caption": caption
                }
            }
            # Send via WhatsApp Business API
            return await self._send_whatsapp_business_media(payload)

    async def _send_image(
        self,
        to_number: str,
        caption: str,
        image_url: str
    ) -> bool:
        """Send an image via WhatsApp."""
        if self.config.provider == 'twilio':
            return await self._send_twilio_message(to_number, caption, image_url)
        else:
            # Implement image sending for WhatsApp Business API
            payload = {
                "messaging_product": "whatsapp",
                "to": to_number,
                "type": "image",
                "image": {
                    "link": image_url,
                    "caption": caption
                }
            }
            return await self._send_whatsapp_business_media(payload)

    async def _send_whatsapp_business_media(self, payload: Dict) -> bool:
        """Send media message via WhatsApp Business API."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.api_url}/messages",
                    headers=self.headers,
                    json=payload
                ) as response:
                    return response.status == 200
        except Exception as e:
            self.logger.error(f"Failed to send media: {str(e)}")
            return False

    async def _generate_pdf_report(self, report: Dict) -> str:
        """
        Generate a PDF report and return its URL.
        In production, this would upload to cloud storage and return the URL.
        """
        # Placeholder - implement PDF generation
        self.logger.info("PDF generation not yet implemented")
        return "https://example.com/report.pdf"

    async def _generate_image_report(self, report: Dict) -> str:
        """
        Generate an image report and return its URL.
        In production, this would create a chart/infographic and upload it.
        """
        # Placeholder - implement image generation
        self.logger.info("Image generation not yet implemented")
        return "https://example.com/report.png"

    async def send_batch_reports(
        self,
        recipients: List[Dict[str, str]],
        report: Dict
    ) -> Dict[str, bool]:
        """
        Send reports to multiple recipients.

        Args:
            recipients: List of dictionaries with 'phone' and optionally 'name'
            report: Report data

        Returns:
            Dictionary mapping phone numbers to send status
        """
        results = {}

        for recipient in recipients:
            phone = recipient.get('phone')
            if phone:
                # Personalize report if name is provided
                personalized_report = report.copy()
                if recipient.get('name'):
                    personalized_report['recipient_name'] = recipient['name']

                success = await self.send_report(phone, personalized_report)
                results[phone] = success

        return results