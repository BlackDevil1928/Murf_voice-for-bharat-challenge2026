import logging
import os
from typing import Any

import httpx

logger = logging.getLogger("webhook")


async def send_discord_escalation(ticket_id: str, summary: dict[str, Any]) -> bool:
    """
    Sends an escalation summary to a Discord channel via Webhook.
    Returns True if successful, False otherwise.
    """
    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not webhook_url:
        logger.warning("DISCORD_WEBHOOK_URL is not set. Ticket created locally only.")
        return False

    # Format the summary as a nice Discord embed
    embed = {
        "title": f"🚨 Human Escalation Required: {ticket_id}",
        "description": "A user has requested human assistance. Details below:",
        "color": 15548997,  # Red color
        "fields": [
            {
                "name": "Who needs help",
                "value": summary.get("who", "Unknown"),
                "inline": True,
            },
            {
                "name": "Urgency",
                "value": summary.get("urgency", "Normal"),
                "inline": True,
            },
            {
                "name": "Language",
                "value": summary.get("language", "Unknown"),
                "inline": True,
            },
            {
                "name": "What happened",
                "value": summary.get("what_happened", "No details provided."),
                "inline": False,
            },
            {
                "name": "What the agent checked",
                "value": summary.get("what_agent_checked", "No prior checks."),
                "inline": False,
            },
            {
                "name": "Follow-up Method",
                "value": summary.get("follow_up", "Unknown"),
                "inline": False,
            },
        ],
        "footer": {"text": "Maya Agent Handoff System | RupeeWise India"},
    }

    payload = {"embeds": [embed]}

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(webhook_url, json=payload)
            response.raise_for_status()
            logger.info(f"Successfully sent ticket {ticket_id} to Discord")
            return True
    except Exception as e:
        logger.error(f"Failed to send Discord webhook: {e}")
        return False
