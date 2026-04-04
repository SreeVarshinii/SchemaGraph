import logging
import httpx
from typing import Dict, Any, Optional

from models.schema import DriftClass

logger = logging.getLogger(__name__)

class AlertingDispatcher:
    def __init__(self, config: Dict[str, str]):
        self.slack_webhook = config.get("slack_webhook")
        self.pagerduty_key = config.get("pagerduty_key")
        self.generic_webhook = config.get("generic_webhook")
        # Email setup omitted for brevity in prototype, but would use smtplib
        self.email_to = config.get("email_to")

    async def _send_slack(self, payload: Dict[str, Any]):
        if not self.slack_webhook: return
        async with httpx.AsyncClient() as client:
            try:
                await client.post(self.slack_webhook, json={"text": str(payload)})
            except Exception as e:
                logger.error(f"Failed to send Slack alert: {e}")

    async def _send_pagerduty(self, payload: Dict[str, Any]):
        if not self.pagerduty_key: return
        # Simple mock for PD Events API v2
        pd_payload = {
            "routing_key": self.pagerduty_key,
            "event_action": "trigger",
            "payload": {
                "summary": payload["summary"],
                "source": payload["source_id"],
                "severity": "critical",
                "custom_details": payload
            }
        }
        async with httpx.AsyncClient() as client:
            try:
                await client.post("https://events.pagerduty.com/v2/enqueue", json=pd_payload)
            except Exception as e:
                logger.error(f"Failed to send PagerDuty alert: {e}")

    async def _send_webhook(self, payload: Dict[str, Any]):
        if not self.generic_webhook: return
        async with httpx.AsyncClient() as client:
            try:
                await client.post(self.generic_webhook, json=payload)
            except Exception as e:
                logger.error(f"Failed to send generic webhook: {e}")
                
    def _send_email(self, payload: Dict[str, Any]):
        if not self.email_to: return
        # Mocking SMTP
        logger.info(f"Sending email alert to {self.email_to}: {payload['summary']}")

    async def dispatch(self, drift_class: DriftClass, payload: Dict[str, Any]):
        """
        payload contains: source_id, source_type, drift_class, drift_score, 
        summary, link, sql, recommended_action
        """
        if drift_class == DriftClass.NO_CHANGE or drift_class == DriftClass.SAFE:
            logger.info(f"SAFE or NO_CHANGE drift detected for {payload.get('source_id')}. Logging only.")
            return

        # WARNING: Slack + Email
        if drift_class == DriftClass.WARNING:
            payload["recommended_action"] = "monitor and review"
            await self._send_slack(payload)
            self._send_email(payload)

        # BREAKING: Slack + Email + PagerDuty + Pipeline block (webhook)
        if drift_class == DriftClass.BREAKING:
            payload["recommended_action"] = "immediate action required"
            await self._send_slack(payload)
            self._send_email(payload)
            await self._send_pagerduty(payload)
            await self._send_webhook(payload) # to block pipeline
