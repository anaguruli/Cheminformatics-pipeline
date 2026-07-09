"""Cheminformatics MS Teams notifications."""

from __future__ import annotations

import http
import logging

import requests

from ..utils.teams import get_webhook_url


def send_message_to_teams(title: str, message: str, color: str = "Good") -> None:
    webhook_url = get_webhook_url()

    payload = {
        "type": "message",
        "attachments": [
            {
                "contentType": "application/vnd.microsoft.card.adaptive",
                "content": {
                    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                    "type": "AdaptiveCard",
                    "version": "1.4",
                    "body": [
                        {
                            "type": "TextBlock",
                            "text": title,
                            "wrap": True,
                            "weight": "Bolder",
                            "color": color,
                            "size": "Medium",
                        },
                        {
                            "type": "TextBlock",
                            "text": message,
                            "wrap": True,
                        },
                    ],
                },
            }
        ],
    }

    response = requests.post(webhook_url, json=payload, timeout=30)

    if response.status_code == http.HTTPStatus.OK:
        logging.info("Teams notification sent successfully.")
    else:
        logging.error(
            "Failed to send Teams notification: %s %s",
            response.status_code,
            response.text,
        )


def notify_dataset_success(dataset_id: str) -> None:
    send_message_to_teams(
        title="Cheminformatics dataset processed",
        message=f"Dataset `{dataset_id}` was processed successfully.",
        color="Good",
    )


def notify_dataset_failure(dataset_id: str, error: str) -> None:
    send_message_to_teams(
        title="Cheminformatics dataset failed",
        message=f"Dataset `{dataset_id}` failed.\n\nError: {error}",
        color="Attention",
    )


def notify_quality_failure(dataset_id: str, error: str) -> None:
    send_message_to_teams(
        title="Cheminformatics data quality check failed",
        message=f"Dataset `{dataset_id}` did not pass quality checks.\n\nError: {error}",
        color="Warning",
    )
