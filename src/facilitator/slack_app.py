"""Slack Bolt application wiring."""

from __future__ import annotations

import logging

from slack_bolt import App
from slack_bolt.adapter.fastapi import SlackRequestHandler

from .brain import FacilitatorBrain
from .settings import Settings

LOGGER = logging.getLogger(__name__)


def build_slack_app(settings: Settings) -> tuple[App, FacilitatorBrain]:
    """Create the Slack Bolt App and attach handlers."""

    app = App(
        token=settings.slack_bot_token.get_secret_value(),
        signing_secret=settings.slack_signing_secret.get_secret_value(),
    )
    brain = FacilitatorBrain(settings)

    try:
        auth = app.client.auth_test()
        brain.register_bot_user(auth["user_id"])
    except Exception:  # pragma: no cover - network failure surfaced via logs
        LOGGER.warning("Unable to resolve bot user id from Slack. Mention filtering may misbehave.")

    @app.event("message")
    def _handle_message(event, say, logger):  # type: ignore[no-redef]
        response = brain.handle_stream_message(event)
        if response:
            logger.debug("Facilitator responding in channel %s", event.get("channel"))
            say(text=response.text, thread_ts=response.thread_ts)

    @app.event("app_mention")
    def _handle_mention(event, say):  # type: ignore[no-redef]
        text = (event.get("text") or "").casefold()
        if not _summary_requested(text, settings):
            say("まとめが必要なときは『この議論をまとめて』のように声をかけてください。")
            return
        channel = event["channel"]
        summary = brain.build_summary(channel)
        thread_ts = event.get("thread_ts") or event.get("ts")
        say(text=summary, thread_ts=thread_ts)

    return app, brain


def build_request_handler(app: App) -> SlackRequestHandler:
    """Expose the FastAPI-compatible request handler."""

    return SlackRequestHandler(app)


def _summary_requested(text: str, settings: Settings) -> bool:
    return any(trigger.casefold() in text for trigger in settings.summary_triggers)


__all__ = ["build_slack_app", "build_request_handler"]
