"""
Fintual API Client
Handles all interactions with the Fintual API to fetch investment data.
"""

import aiohttp
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass


@dataclass
class InvestmentData:
    """Data structure for investment information."""
    goal_id: str
    goal_name: str
    current_value: float
    invested_amount: float
    profit_loss: float
    profit_loss_percentage: float
    last_update: datetime
    deposits: List[Dict]
    withdrawals: List[Dict]
    performance_history: List[Dict]


class FintualClient:
    """Client for interacting with Fintual API."""

    BASE_URL = "https://fintual.cl/api"

    def __init__(self, token: str):
        """
        Initialize the Fintual API client.

        Args:
            token: Fintual API token for authentication
        """
        self.token = token
        self.headers = {
            "Accept": "application/json",
            "Authorization": f"Token {token}"
        }
        self.logger = logging.getLogger(__name__)

    async def _make_request(
        self,
        endpoint: str,
        method: str = "GET",
        params: Optional[Dict] = None
    ) -> Optional[Dict]:
        """
        Make an HTTP request to the Fintual API.

        Args:
            endpoint: API endpoint
            method: HTTP method
            params: Query parameters

        Returns:
            Response data as dictionary or None if error
        """
        url = f"{self.BASE_URL}/{endpoint}"

        try:
            async with aiohttp.ClientSession() as session:
                async with session.request(
                    method,
                    url,
                    headers=self.headers,
                    params=params
                ) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        self.logger.error(
                            f"API request failed: {response.status} - {await response.text()}"
                        )
                        return None

        except Exception as e:
            self.logger.error(f"Request error: {str(e)}")
            return None

    async def get_user_info(self) -> Optional[Dict]:
        """
        Get authenticated user information.

        Returns:
            User information dictionary
        """
        return await self._make_request("user")

    async def get_goals(self) -> Optional[List[Dict]]:
        """
        Get all investment goals for the authenticated user.

        Returns:
            List of goal dictionaries
        """
        response = await self._make_request("goals")
        return response.get("data", []) if response else None

    async def get_goal_data(self, goal_id: str) -> Optional[InvestmentData]:
        """
        Get detailed investment data for a specific goal.

        Args:
            goal_id: Fintual goal ID

        Returns:
            InvestmentData object with goal details
        """
        # Fetch goal details
        goal_response = await self._make_request(f"goals/{goal_id}")
        if not goal_response:
            return None

        goal_data = goal_response.get("data", {})

        # Fetch performance history
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)  # Last year of data

        performance_params = {
            "from": start_date.strftime("%Y-%m-%d"),
            "to": end_date.strftime("%Y-%m-%d")
        }
        performance_response = await self._make_request(
            f"goals/{goal_id}/performance",
            params=performance_params
        )

        # Fetch deposits and withdrawals
        deposits_response = await self._make_request(f"goals/{goal_id}/deposits")
        withdrawals_response = await self._make_request(f"goals/{goal_id}/withdrawals")

        # Parse and structure the data
        attributes = goal_data.get("attributes", {})

        investment_data = InvestmentData(
            goal_id=goal_id,
            goal_name=attributes.get("name", ""),
            current_value=float(attributes.get("nav", 0)),
            invested_amount=float(attributes.get("deposited", 0)),
            profit_loss=float(attributes.get("profit", 0)),
            profit_loss_percentage=float(attributes.get("profit_percentage", 0)),
            last_update=datetime.now(),
            deposits=deposits_response.get("data", []) if deposits_response else [],
            withdrawals=withdrawals_response.get("data", []) if withdrawals_response else [],
            performance_history=performance_response.get("data", []) if performance_response else []
        )

        return investment_data

    async def get_portfolio_composition(self, goal_id: str) -> Optional[Dict]:
        """
        Get the portfolio composition for a specific goal.

        Args:
            goal_id: Fintual goal ID

        Returns:
            Portfolio composition data
        """
        return await self._make_request(f"goals/{goal_id}/portfolio")

    async def get_market_indicators(self) -> Optional[Dict]:
        """
        Get current market indicators and indices.

        Returns:
            Market indicators data
        """
        return await self._make_request("market/indicators")

    async def validate_token(self) -> bool:
        """
        Validate if the token is valid.

        Returns:
            True if valid, False otherwise
        """
        user_info = await self.get_user_info()
        return user_info is not None