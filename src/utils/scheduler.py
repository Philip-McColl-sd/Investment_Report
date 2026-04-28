"""
Report Scheduler
Handles scheduling of periodic investment reports.
"""

import asyncio
import logging
from typing import Dict, Callable, Optional, Any
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from dataclasses import dataclass


@dataclass
class ScheduledJob:
    """Represents a scheduled report job."""
    job_id: str
    goal_id: str
    phone_number: str
    schedule: str
    created_at: datetime
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    is_active: bool = True


class ReportScheduler:
    """Manages scheduled investment report generation and delivery."""

    def __init__(self, timezone: str = "UTC"):
        """
        Initialize the scheduler.

        Args:
            timezone: Timezone for scheduling (default: UTC)
        """
        self.scheduler = AsyncIOScheduler(timezone=timezone)
        self.jobs: Dict[str, ScheduledJob] = {}
        self.logger = logging.getLogger(__name__)
        self._running = False

    def start(self):
        """Start the scheduler."""
        if not self._running:
            self.scheduler.start()
            self._running = True
            self.logger.info("Report scheduler started")

    def stop(self):
        """Stop the scheduler."""
        if self._running:
            self.scheduler.shutdown()
            self._running = False
            self.logger.info("Report scheduler stopped")

    def add_job(
        self,
        report_function: Callable,
        goal_id: str,
        phone_number: str,
        schedule: str = "daily",
        **kwargs
    ) -> str:
        """
        Add a new scheduled report job.

        Args:
            report_function: Async function to generate and send report
            goal_id: Fintual goal ID
            phone_number: Recipient's WhatsApp number
            schedule: Schedule frequency ('daily', 'weekly', 'monthly')
            **kwargs: Additional arguments for the report function

        Returns:
            Job ID
        """
        job_id = f"{goal_id}_{phone_number}_{schedule}"

        # Remove existing job if present
        if job_id in self.jobs:
            self.remove_job(job_id)

        # Create trigger based on schedule
        trigger = self._create_trigger(schedule)

        if not trigger:
            raise ValueError(f"Invalid schedule: {schedule}")

        # Add job to scheduler
        job = self.scheduler.add_job(
            self._wrap_report_function(report_function),
            trigger=trigger,
            id=job_id,
            kwargs={
                "goal_id": goal_id,
                "phone_number": phone_number,
                "job_id": job_id,
                **kwargs
            }
        )

        # Track job
        scheduled_job = ScheduledJob(
            job_id=job_id,
            goal_id=goal_id,
            phone_number=phone_number,
            schedule=schedule,
            created_at=datetime.now(),
            next_run=job.next_run_time
        )

        self.jobs[job_id] = scheduled_job

        self.logger.info(f"Added {schedule} report job for goal {goal_id}")
        return job_id

    def remove_job(self, job_id: str) -> bool:
        """
        Remove a scheduled job.

        Args:
            job_id: Job ID to remove

        Returns:
            True if removed successfully, False if not found
        """
        try:
            self.scheduler.remove_job(job_id)
            if job_id in self.jobs:
                del self.jobs[job_id]
            self.logger.info(f"Removed job: {job_id}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to remove job {job_id}: {str(e)}")
            return False

    def pause_job(self, job_id: str) -> bool:
        """
        Pause a scheduled job.

        Args:
            job_id: Job ID to pause

        Returns:
            True if paused successfully, False if not found
        """
        try:
            self.scheduler.pause_job(job_id)
            if job_id in self.jobs:
                self.jobs[job_id].is_active = False
            self.logger.info(f"Paused job: {job_id}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to pause job {job_id}: {str(e)}")
            return False

    def resume_job(self, job_id: str) -> bool:
        """
        Resume a paused job.

        Args:
            job_id: Job ID to resume

        Returns:
            True if resumed successfully, False if not found
        """
        try:
            self.scheduler.resume_job(job_id)
            if job_id in self.jobs:
                self.jobs[job_id].is_active = True
            self.logger.info(f"Resumed job: {job_id}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to resume job {job_id}: {str(e)}")
            return False

    def get_jobs(self) -> Dict[str, ScheduledJob]:
        """
        Get all scheduled jobs.

        Returns:
            Dictionary of job IDs to ScheduledJob objects
        """
        # Update next run times
        for job_id, scheduled_job in self.jobs.items():
            scheduler_job = self.scheduler.get_job(job_id)
            if scheduler_job:
                scheduled_job.next_run = scheduler_job.next_run_time

        return self.jobs.copy()

    def get_job(self, job_id: str) -> Optional[ScheduledJob]:
        """
        Get a specific job.

        Args:
            job_id: Job ID

        Returns:
            ScheduledJob object or None if not found
        """
        return self.jobs.get(job_id)

    def _create_trigger(self, schedule: str) -> Optional[Any]:
        """
        Create a trigger based on schedule string.

        Args:
            schedule: Schedule frequency

        Returns:
            APScheduler trigger object
        """
        schedule_lower = schedule.lower()

        if schedule_lower == "daily":
            # Run every day at 9:00 AM
            return CronTrigger(hour=9, minute=0)

        elif schedule_lower == "weekly":
            # Run every Monday at 9:00 AM
            return CronTrigger(day_of_week=0, hour=9, minute=0)

        elif schedule_lower == "monthly":
            # Run on the 1st of every month at 9:00 AM
            return CronTrigger(day=1, hour=9, minute=0)

        elif schedule_lower == "quarterly":
            # Run every 3 months on the 1st at 9:00 AM
            return CronTrigger(month="1,4,7,10", day=1, hour=9, minute=0)

        elif schedule_lower == "yearly":
            # Run every January 1st at 9:00 AM
            return CronTrigger(month=1, day=1, hour=9, minute=0)

        elif schedule_lower.startswith("every_"):
            # Parse custom intervals like "every_2_hours", "every_30_minutes"
            parts = schedule_lower.split("_")
            if len(parts) >= 3:
                try:
                    interval_value = int(parts[1])
                    interval_unit = parts[2]

                    if interval_unit in ["hour", "hours"]:
                        return IntervalTrigger(hours=interval_value)
                    elif interval_unit in ["minute", "minutes"]:
                        return IntervalTrigger(minutes=interval_value)
                    elif interval_unit in ["day", "days"]:
                        return IntervalTrigger(days=interval_value)

                except ValueError:
                    pass

        # Try to parse as cron expression
        try:
            # Assume it's a cron expression (minute hour day month day_of_week)
            return CronTrigger.from_crontab(schedule)
        except Exception:
            pass

        self.logger.error(f"Unknown schedule format: {schedule}")
        return None

    def _wrap_report_function(self, report_function: Callable) -> Callable:
        """
        Wrap the report function to handle job tracking and error handling.

        Args:
            report_function: Original report function

        Returns:
            Wrapped function
        """
        async def wrapped_function(**kwargs):
            job_id = kwargs.get("job_id")
            goal_id = kwargs.get("goal_id")
            phone_number = kwargs.get("phone_number")

            self.logger.info(f"Executing scheduled report job: {job_id}")

            try:
                # Update last run time
                if job_id in self.jobs:
                    self.jobs[job_id].last_run = datetime.now()

                # Execute the report function
                success = await report_function(**kwargs)

                if success:
                    self.logger.info(
                        f"Successfully sent scheduled report for goal {goal_id} to {phone_number}"
                    )
                else:
                    self.logger.error(
                        f"Failed to send scheduled report for goal {goal_id} to {phone_number}"
                    )

            except Exception as e:
                self.logger.error(f"Error in scheduled job {job_id}: {str(e)}")

        return wrapped_function

    def add_one_time_job(
        self,
        report_function: Callable,
        run_time: datetime,
        goal_id: str,
        phone_number: str,
        **kwargs
    ) -> str:
        """
        Add a one-time scheduled report job.

        Args:
            report_function: Async function to generate and send report
            run_time: When to run the job
            goal_id: Fintual goal ID
            phone_number: Recipient's WhatsApp number
            **kwargs: Additional arguments for the report function

        Returns:
            Job ID
        """
        job_id = f"onetime_{goal_id}_{phone_number}_{run_time.timestamp()}"

        # Add job to scheduler
        job = self.scheduler.add_job(
            self._wrap_report_function(report_function),
            trigger="date",
            run_date=run_time,
            id=job_id,
            kwargs={
                "goal_id": goal_id,
                "phone_number": phone_number,
                "job_id": job_id,
                **kwargs
            }
        )

        # Track job
        scheduled_job = ScheduledJob(
            job_id=job_id,
            goal_id=goal_id,
            phone_number=phone_number,
            schedule="one_time",
            created_at=datetime.now(),
            next_run=run_time
        )

        self.jobs[job_id] = scheduled_job

        self.logger.info(f"Added one-time report job for {run_time}")
        return job_id

    def get_next_jobs(self, limit: int = 10) -> List[ScheduledJob]:
        """
        Get the next jobs to run.

        Args:
            limit: Maximum number of jobs to return

        Returns:
            List of next scheduled jobs
        """
        jobs = []
        for scheduled_job in self.jobs.values():
            if scheduled_job.is_active and scheduled_job.next_run:
                jobs.append(scheduled_job)

        # Sort by next run time
        jobs.sort(key=lambda x: x.next_run)
        return jobs[:limit]