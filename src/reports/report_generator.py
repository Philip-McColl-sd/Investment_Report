"""
Report Generator
Creates formatted investment reports from Fintual data.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
import json
import matplotlib.pyplot as plt
import pandas as pd
from io import BytesIO
import base64


@dataclass
class ReportSection:
    """Represents a section of the investment report."""
    title: str
    content: Any
    visualization: Optional[bytes] = None


class ReportGenerator:
    """Generates investment reports in various formats."""

    def __init__(self):
        """Initialize the report generator."""
        self.logger = logging.getLogger(__name__)

    def create_report(
        self,
        investment_data: 'InvestmentData',
        period: str = "monthly",
        include_charts: bool = True
    ) -> Dict:
        """
        Create a comprehensive investment report.

        Args:
            investment_data: Investment data from Fintual API
            period: Report period (daily, weekly, monthly, yearly)
            include_charts: Whether to include chart visualizations

        Returns:
            Dictionary containing report data
        """
        report = {
            "generated_at": datetime.now().isoformat(),
            "period": period,
            "goal_id": investment_data.goal_id,
            "goal_name": investment_data.goal_name,
            "current_value": investment_data.current_value,
            "invested_amount": investment_data.invested_amount,
            "profit_loss": investment_data.profit_loss,
            "return_percentage": investment_data.profit_loss_percentage,
        }

        # Calculate period-specific metrics
        period_metrics = self._calculate_period_metrics(
            investment_data,
            period
        )
        report.update(period_metrics)

        # Add performance analysis
        performance_analysis = self._analyze_performance(
            investment_data.performance_history
        )
        report["performance_analysis"] = performance_analysis

        # Add transaction summary
        transaction_summary = self._summarize_transactions(
            investment_data.deposits,
            investment_data.withdrawals
        )
        report["transaction_summary"] = transaction_summary

        # Generate recommendations
        recommendations = self._generate_recommendations(
            investment_data,
            performance_analysis
        )
        report["recommendations"] = recommendations

        # Add visualizations if requested
        if include_charts:
            charts = self._generate_charts(investment_data)
            report["charts"] = charts

        return report

    def _calculate_period_metrics(
        self,
        investment_data: 'InvestmentData',
        period: str
    ) -> Dict:
        """
        Calculate metrics for the specified period.

        Args:
            investment_data: Investment data
            period: Report period

        Returns:
            Dictionary with period-specific metrics
        """
        metrics = {}

        # Define period in days
        period_days = {
            "daily": 1,
            "weekly": 7,
            "monthly": 30,
            "yearly": 365
        }

        days = period_days.get(period, 30)
        start_date = datetime.now() - timedelta(days=days)

        # Filter performance history for the period
        period_performance = [
            p for p in investment_data.performance_history
            if datetime.fromisoformat(p.get("date", "")) >= start_date
        ]

        if period_performance:
            # Calculate period return
            start_value = period_performance[0].get("value", 0)
            end_value = period_performance[-1].get("value", 0)

            if start_value > 0:
                period_return = ((end_value - start_value) / start_value) * 100
            else:
                period_return = 0

            metrics[f"{period}_return"] = round(period_return, 2)

            # Calculate volatility
            values = [p.get("value", 0) for p in period_performance]
            if len(values) > 1:
                returns = pd.Series(values).pct_change().dropna()
                volatility = returns.std() * (252 ** 0.5)  # Annualized
                metrics[f"{period}_volatility"] = round(volatility * 100, 2)

        # Add YTD and annual returns
        ytd_return = self._calculate_ytd_return(investment_data.performance_history)
        annual_return = self._calculate_annual_return(investment_data.performance_history)

        metrics["ytd_return"] = ytd_return
        metrics["annual_return"] = annual_return

        return metrics

    def _analyze_performance(self, performance_history: List[Dict]) -> Dict:
        """
        Analyze investment performance trends.

        Args:
            performance_history: List of performance data points

        Returns:
            Performance analysis dictionary
        """
        if not performance_history:
            return {}

        analysis = {
            "trend": "stable",
            "best_day": None,
            "worst_day": None,
            "max_drawdown": 0,
            "recovery_time": 0
        }

        # Convert to pandas DataFrame for easier analysis
        df = pd.DataFrame(performance_history)
        if not df.empty and "value" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
            df = df.sort_values("date")

            # Calculate daily returns
            df["returns"] = df["value"].pct_change()

            # Find best and worst days
            if not df["returns"].isna().all():
                best_idx = df["returns"].idxmax()
                worst_idx = df["returns"].idxmin()

                analysis["best_day"] = {
                    "date": df.loc[best_idx, "date"].strftime("%Y-%m-%d"),
                    "return": round(df.loc[best_idx, "returns"] * 100, 2)
                }

                analysis["worst_day"] = {
                    "date": df.loc[worst_idx, "date"].strftime("%Y-%m-%d"),
                    "return": round(df.loc[worst_idx, "returns"] * 100, 2)
                }

            # Calculate maximum drawdown
            cumulative_returns = (1 + df["returns"]).cumprod()
            running_max = cumulative_returns.expanding().max()
            drawdown = (cumulative_returns - running_max) / running_max
            max_drawdown = drawdown.min()
            analysis["max_drawdown"] = round(max_drawdown * 100, 2)

            # Determine trend
            if len(df) >= 30:
                recent_mean = df["value"].tail(10).mean()
                older_mean = df["value"].head(10).mean()

                if recent_mean > older_mean * 1.05:
                    analysis["trend"] = "upward"
                elif recent_mean < older_mean * 0.95:
                    analysis["trend"] = "downward"

        return analysis

    def _summarize_transactions(
        self,
        deposits: List[Dict],
        withdrawals: List[Dict]
    ) -> Dict:
        """
        Summarize deposit and withdrawal transactions.

        Args:
            deposits: List of deposit transactions
            withdrawals: List of withdrawal transactions

        Returns:
            Transaction summary dictionary
        """
        summary = {
            "total_deposits": 0,
            "total_withdrawals": 0,
            "deposit_count": len(deposits),
            "withdrawal_count": len(withdrawals),
            "recent_transactions": []
        }

        # Calculate totals
        for deposit in deposits:
            summary["total_deposits"] += deposit.get("amount", 0)

        for withdrawal in withdrawals:
            summary["total_withdrawals"] += withdrawal.get("amount", 0)

        # Get recent transactions
        all_transactions = []

        for deposit in deposits:
            all_transactions.append({
                "type": "deposit",
                "amount": deposit.get("amount", 0),
                "date": deposit.get("date", "")
            })

        for withdrawal in withdrawals:
            all_transactions.append({
                "type": "withdrawal",
                "amount": withdrawal.get("amount", 0),
                "date": withdrawal.get("date", "")
            })

        # Sort by date and get most recent
        all_transactions.sort(
            key=lambda x: datetime.fromisoformat(x["date"]) if x["date"] else datetime.min,
            reverse=True
        )

        summary["recent_transactions"] = all_transactions[:5]

        return summary

    def _generate_recommendations(
        self,
        investment_data: 'InvestmentData',
        performance_analysis: Dict
    ) -> List[str]:
        """
        Generate investment recommendations based on data.

        Args:
            investment_data: Investment data
            performance_analysis: Performance analysis results

        Returns:
            List of recommendation strings
        """
        recommendations = []

        # Check return performance
        if investment_data.profit_loss_percentage < -10:
            recommendations.append(
                "Consider reviewing your investment strategy due to significant losses."
            )
        elif investment_data.profit_loss_percentage > 20:
            recommendations.append(
                "Excellent performance! Consider taking some profits if needed."
            )

        # Check drawdown
        max_drawdown = performance_analysis.get("max_drawdown", 0)
        if max_drawdown < -20:
            recommendations.append(
                "High volatility detected. Consider diversifying your portfolio."
            )

        # Check activity
        transaction_count = len(investment_data.deposits) + len(investment_data.withdrawals)
        if transaction_count == 0:
            recommendations.append(
                "No recent activity. Consider regular contributions for dollar-cost averaging."
            )

        # Check trend
        trend = performance_analysis.get("trend", "stable")
        if trend == "downward":
            recommendations.append(
                "Downward trend detected. Monitor closely and consider your risk tolerance."
            )

        # Default recommendation if none generated
        if not recommendations:
            recommendations.append(
                "Your investment is performing within normal parameters. Stay the course!"
            )

        return recommendations

    def _generate_charts(self, investment_data: 'InvestmentData') -> Dict[str, str]:
        """
        Generate chart visualizations for the report.

        Args:
            investment_data: Investment data

        Returns:
            Dictionary of chart names to base64-encoded images
        """
        charts = {}

        try:
            # Performance chart
            performance_chart = self._create_performance_chart(
                investment_data.performance_history
            )
            if performance_chart:
                charts["performance"] = performance_chart

            # Asset allocation pie chart (if available)
            # This would need portfolio composition data

            # Transaction timeline
            transaction_chart = self._create_transaction_chart(
                investment_data.deposits,
                investment_data.withdrawals
            )
            if transaction_chart:
                charts["transactions"] = transaction_chart

        except Exception as e:
            self.logger.error(f"Error generating charts: {str(e)}")

        return charts

    def _create_performance_chart(self, performance_history: List[Dict]) -> Optional[str]:
        """
        Create a performance line chart.

        Args:
            performance_history: List of performance data points

        Returns:
            Base64-encoded image string
        """
        if not performance_history:
            return None

        try:
            df = pd.DataFrame(performance_history)
            df["date"] = pd.to_datetime(df["date"])
            df = df.sort_values("date")

            plt.figure(figsize=(10, 6))
            plt.plot(df["date"], df["value"], linewidth=2, color='#2E86AB')
            plt.fill_between(df["date"], df["value"], alpha=0.3, color='#2E86AB')

            plt.title("Investment Performance", fontsize=16, fontweight='bold')
            plt.xlabel("Date")
            plt.ylabel("Value ($)")
            plt.grid(True, alpha=0.3)
            plt.tight_layout()

            # Convert to base64
            buffer = BytesIO()
            plt.savefig(buffer, format='png')
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.read()).decode()
            plt.close()

            return image_base64

        except Exception as e:
            self.logger.error(f"Error creating performance chart: {str(e)}")
            return None

    def _create_transaction_chart(
        self,
        deposits: List[Dict],
        withdrawals: List[Dict]
    ) -> Optional[str]:
        """
        Create a transaction timeline chart.

        Args:
            deposits: List of deposits
            withdrawals: List of withdrawals

        Returns:
            Base64-encoded image string
        """
        if not deposits and not withdrawals:
            return None

        try:
            # Prepare data
            transactions = []

            for deposit in deposits:
                transactions.append({
                    "date": pd.to_datetime(deposit.get("date")),
                    "amount": deposit.get("amount", 0),
                    "type": "deposit"
                })

            for withdrawal in withdrawals:
                transactions.append({
                    "date": pd.to_datetime(withdrawal.get("date")),
                    "amount": -withdrawal.get("amount", 0),
                    "type": "withdrawal"
                })

            df = pd.DataFrame(transactions)
            df = df.sort_values("date")

            plt.figure(figsize=(10, 6))

            # Create bar chart
            colors = ['green' if x > 0 else 'red' for x in df["amount"]]
            plt.bar(df["date"], df["amount"], color=colors, alpha=0.7, width=5)

            plt.title("Transaction History", fontsize=16, fontweight='bold')
            plt.xlabel("Date")
            plt.ylabel("Amount ($)")
            plt.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
            plt.grid(True, alpha=0.3)
            plt.tight_layout()

            # Convert to base64
            buffer = BytesIO()
            plt.savefig(buffer, format='png')
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.read()).decode()
            plt.close()

            return image_base64

        except Exception as e:
            self.logger.error(f"Error creating transaction chart: {str(e)}")
            return None

    def _calculate_ytd_return(self, performance_history: List[Dict]) -> float:
        """Calculate year-to-date return."""
        if not performance_history:
            return 0.0

        current_year = datetime.now().year
        year_start = datetime(current_year, 1, 1)

        ytd_data = [
            p for p in performance_history
            if datetime.fromisoformat(p.get("date", "")) >= year_start
        ]

        if ytd_data:
            start_value = ytd_data[0].get("value", 0)
            end_value = ytd_data[-1].get("value", 0)

            if start_value > 0:
                return round(((end_value - start_value) / start_value) * 100, 2)

        return 0.0

    def _calculate_annual_return(self, performance_history: List[Dict]) -> float:
        """Calculate annualized return."""
        if not performance_history or len(performance_history) < 2:
            return 0.0

        first_date = datetime.fromisoformat(performance_history[0].get("date", ""))
        last_date = datetime.fromisoformat(performance_history[-1].get("date", ""))
        days_held = (last_date - first_date).days

        if days_held < 1:
            return 0.0

        start_value = performance_history[0].get("value", 0)
        end_value = performance_history[-1].get("value", 0)

        if start_value > 0:
            total_return = (end_value - start_value) / start_value
            annual_return = ((1 + total_return) ** (365 / days_held)) - 1
            return round(annual_return * 100, 2)

        return 0.0