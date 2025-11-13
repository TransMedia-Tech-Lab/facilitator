"""Application configuration modeling."""

from __future__ import annotations

from typing import Iterable, List

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    slack_bot_token: SecretStr = Field(..., alias="SLACK_BOT_TOKEN")
    slack_signing_secret: SecretStr = Field(..., alias="SLACK_SIGNING_SECRET")

    app_host: str = Field("0.0.0.0", alias="FACILITATOR_HOST")
    app_port: int = Field(8080, alias="FACILITATOR_PORT")
    slack_endpoint: str = Field(
        "/slack/events",
        alias="FACILITATOR_SLACK_ENDPOINT",
        description="Path for Slack challenge/events",
    )

    conversation_retention: int = Field(30, alias="FACILITATOR_CONVERSATION_RETENTION")
    max_summary_messages: int = Field(25, alias="FACILITATOR_MAX_SUMMARY_MESSAGES")
    min_engagement_gap_seconds: int = Field(120, alias="FACILITATOR_ENGAGEMENT_GAP_SECONDS")
    focus_message_threshold: int = Field(4, alias="FACILITATOR_FOCUS_THRESHOLD")

    summary_triggers: List[str] = Field(
        default_factory=lambda: ["まとめて", "まとめ", "サマリ", "振り返り"],
        alias="FACILITATOR_SUMMARY_TRIGGERS",
    )
    guidance_keywords: List[str] = Field(
        default_factory=lambda: ["どう", "わから", "不明", "help", "?", "課題"],
        alias="FACILITATOR_GUIDANCE_KEYWORDS",
    )
    off_topic_keywords: List[str] = Field(
        default_factory=lambda: ["雑談", "ランチ", "ゲーム", "飲み", "アニメ", "旅行"],
        alias="FACILITATOR_OFF_TOPIC_KEYWORDS",
    )

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local"),
        extra="ignore",
        populate_by_name=True,
    )

    @field_validator("summary_triggers", "guidance_keywords", "off_topic_keywords", mode="before")
    @classmethod
    def _split_csv(cls, value: Iterable[str] | str) -> List[str]:
        """Allow comma separated strings in env variables."""

        if isinstance(value, str):
            return [chunk.strip() for chunk in value.split(",") if chunk.strip()]
        return list(value)


__all__ = ["Settings"]
