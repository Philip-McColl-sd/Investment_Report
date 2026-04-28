#!/usr/bin/env python3
"""
Investment Report Generator
Main application entry point that orchestrates fetching investment data from Fintual API
and sending reports via WhatsApp.
"""

import asyncio
import argparse
import logging
from datetime import datetime
from typing import Optional

from config.settings import Settings
from api.fintual_client import FintualClient
from reports.report_generator import ReportGenerator
from messaging.whatsapp_sender import WhatsAppSender
from utils.scheduler import ReportScheduler


class InvestmentReportApp:
    """Main application class for investment report generation and distribution."""

    def __init__(self):
        self.settings = Settings()
        self.fintual_client = FintualClient(self.settings.fintual_token)
        self.report_generator = ReportGenerator()
        self.whatsapp_sender = WhatsAppSender(self.settings.whatsapp_config)
        self.scheduler = ReportScheduler()

        # Setup logging
        logging.basicConfig(
            level=self.settings.log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)

    async def generate_and_send_report(
        self,
        goal_id: str,
        phone_number: str,
        period: str = "monthly"
    ) -> bool:
        """
        Generate an investment report and send it via WhatsApp.

        Args:
            goal_id: Fintual goal ID
            phone_number: Recipient's WhatsApp number
            period: Report period (daily, weekly, monthly, yearly)

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.logger.info(f"Starting report generation for goal {goal_id}")

            # Fetch investment data from Fintual
            investment_data = await self.fintual_client.get_goal_data(goal_id)

            if not investment_data:
                self.logger.error(f"Failed to fetch data for goal {goal_id}")
                return False

            # Generate the report
            report = self.report_generator.create_report(
                investment_data,
                period=period
            )

            # Send via WhatsApp
            success = await self.whatsapp_sender.send_report(
                phone_number,
                report
            )

            if success:
                self.logger.info(f"Report successfully sent to {phone_number}")
            else:
                self.logger.error(f"Failed to send report to {phone_number}")

            return success

        except Exception as e:
            self.logger.error(f"Error in generate_and_send_report: {str(e)}")
            return False

    def schedule_periodic_report(
        self,
        goal_id: str,
        phone_number: str,
        schedule: str = "daily"
    ):
        """
        Schedule periodic report generation and sending.

        Args:
            goal_id: Fintual goal ID
            phone_number: Recipient's WhatsApp number
            schedule: Schedule frequency (daily, weekly, monthly)
        """
        self.scheduler.add_job(
            self.generate_and_send_report,
            goal_id=goal_id,
            phone_number=phone_number,
            schedule=schedule
        )
        self.logger.info(f"Scheduled {schedule} report for goal {goal_id}")

    def run(self):
        """Run the application based on command line arguments."""
        parser = argparse.ArgumentParser(description='Investment Report Generator')
        parser.add_argument('--goal-id', required=True, help='Fintual goal ID')
        parser.add_argument('--phone', required=True, help='WhatsApp phone number')
        parser.add_argument('--period', default='monthly',
                          choices=['daily', 'weekly', 'monthly', 'yearly'],
                          help='Report period')
        parser.add_argument('--schedule', action='store_true',
                          help='Schedule periodic reports')
        parser.add_argument('--frequency', default='daily',
                          choices=['daily', 'weekly', 'monthly'],
                          help='Schedule frequency for periodic reports')

        args = parser.parse_args()

        if args.schedule:
            # Schedule periodic reports
            self.schedule_periodic_report(
                args.goal_id,
                args.phone,
                args.frequency
            )
            # Keep the scheduler running
            self.scheduler.start()
        else:
            # Generate and send a single report
            asyncio.run(self.generate_and_send_report(
                args.goal_id,
                args.phone,
                args.period
            ))


if __name__ == "__main__":
    app = InvestmentReportApp()
    app.run()