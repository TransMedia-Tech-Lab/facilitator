"""Conversation heuristics for the facilitator bot."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Sequence, Set

from .memory import ConversationMemory, MessageRecord, slack_ts_to_datetime
from .settings import Settings

_TOKEN_PATTERN = re.compile(r"[\w一-龯ぁ-んァ-ン]+", re.UNICODE)
_STOPWORDS = {
    "the",
    "this",
    "that",
    "and",
    "with",
    "for",
    "です",
    "ます",
    "こと",
    "よう",
    "ため",
    "から",
    "ので",
}


@dataclass(slots=True)
class BotResponse:
    """Structured response payload for Slack."""

    text: str
    thread_ts: Optional[str] = None


class FacilitatorBrain:
    """Lightweight reasoning layer for conversations."""

    def __init__(self, settings: Settings, memory: Optional[ConversationMemory] = None) -> None:
        self.settings = settings
        self.memory = memory or ConversationMemory(settings.conversation_retention)
        self.bot_user_id: Optional[str] = None
        self._last_engagement: dict[str, datetime] = {}
        self._channel_topics: dict[str, Counter[str]] = defaultdict(Counter)

    def register_bot_user(self, user_id: str) -> None:
        self.bot_user_id = user_id

    def handle_stream_message(self, event: dict) -> Optional[BotResponse]:
        """Process a Slack message event and decide whether to respond."""

        if event.get("subtype"):
            return None

        user = event.get("user")
        if user is None or user == self.bot_user_id:
            return None

        text = (event.get("text") or "").strip()
        if not text:
            return None

        if self.bot_user_id and f"<@{self.bot_user_id}>" in text:
            # Defer to the mention handler so we do not double respond.
            return None

        channel = event["channel"]
        thread_ts = event.get("thread_ts") or event.get("ts")
        ts = slack_ts_to_datetime(event.get("ts"))

        record = MessageRecord(channel=channel, user=user, text=text, ts=ts, thread_ts=thread_ts)
        self.memory.add(record)
        keywords = self._extract_keywords(text)
        if keywords:
            self._channel_topics[channel].update(keywords)

        if not self._engagement_allowed(channel, ts):
            return None

        if self._needs_guidance(text):
            return self._build_guidance(record)

        if self._is_off_topic(keywords, channel):
            return self._build_refocus(record)

        return None

    def build_summary(self, channel: str) -> str:
        """Produce a short textual summary for a Slack channel."""

        recent = self.memory.recent(channel, self.settings.max_summary_messages)
        if not recent:
            return "まだ会話が記録されていません。"

        highlights = self._highlight_points(recent)
        actions = self._derive_next_actions(recent)
        focus = ", ".join(self._dominant_topics(channel)) or "議論の中心"

        lines = [f"直近の焦点: {focus}"]
        if highlights:
            lines.append("--- ハイライト")
            lines.extend(highlights)
        if actions:
            lines.append("--- 次に確認したいこと")
            lines.extend(actions)
        else:
            lines.append("--- 次のステップ")
            lines.append("・担当と期限を決めてタスク化しましょう")
        return "\n".join(lines)

    def _highlight_points(self, messages: Sequence[MessageRecord]) -> List[str]:
        seen: Set[str] = set()
        bullets: List[str] = []
        for record in messages[-10:]:
            cleaned = record.text.strip()
            if len(cleaned) < 6:
                continue
            key = cleaned.lower()
            if key in seen:
                continue
            seen.add(key)
            bullets.append(f"・<@{record.user}> {cleaned}")
        return bullets[:5]

    def _derive_next_actions(self, messages: Sequence[MessageRecord]) -> List[str]:
        hints = []
        for record in reversed(messages):
            text = record.text
            if any(token in text for token in ("TODO", "対応", "確認", "次", "action")):
                hints.append(f"・<@{record.user}> {text}")
            if len(hints) >= 4:
                break
        return list(reversed(hints))

    def _engagement_allowed(self, channel: str, ts: datetime) -> bool:
        last = self._last_engagement.get(channel)
        if last and (ts - last).total_seconds() < self.settings.min_engagement_gap_seconds:
            return False
        self._last_engagement[channel] = ts
        return True

    def _needs_guidance(self, text: str) -> bool:
        folded = text.casefold()
        return any(keyword.casefold() in folded for keyword in self.settings.guidance_keywords)

    def _is_off_topic(self, keywords: Sequence[str], channel: str) -> bool:
        if not keywords:
            return False
        if len(self._channel_topics[channel]) < self.settings.focus_message_threshold:
            return False
        focus_terms = self._dominant_topics(channel)
        if not focus_terms:
            return False
        keyword_set = set(keywords)
        if keyword_set & focus_terms:
            return False
        off_topic_terms = {kw.casefold() for kw in self.settings.off_topic_keywords}
        if keyword_set & off_topic_terms:
            return True
        return len(keyword_set) > 1

    def _dominant_topics(self, channel: str) -> Set[str]:
        counter = self._channel_topics[channel]
        return {term for term, count in counter.most_common(5) if count > 1}

    def _build_guidance(self, record: MessageRecord) -> BotResponse:
        focus_terms = self._dominant_topics(record.channel)
        focus_hint = ", ".join(focus_terms) if focus_terms else "共有されたゴール"
        prompts = (
            "成功の定義は言語化できていますか？",
            "現状のボトルネックは何か1文で表現できますか？",
            "どのアウトプットをいつ欲しいか決められていますか？",
        )
        body = "\n".join(f"・{prompt}" for prompt in prompts)
        text = (
            f"いったん {focus_hint} を確認させてください。\n"
            "問題の芯をそろえるために次を教えてください:\n"
            f"{body}"
        )
        return BotResponse(text=text, thread_ts=record.thread_ts)

    def _build_refocus(self, record: MessageRecord) -> BotResponse:
        focus_terms = self._dominant_topics(record.channel)
        focus_hint = ", ".join(focus_terms) if focus_terms else "最初に合意した目的"
        text = (
            "少し雑談に寄っているかもしれません。\n"
            f"いまのゴール({focus_hint})に戻れるよう、決めたいことを1行で書いてみませんか？"
        )
        return BotResponse(text=text, thread_ts=record.thread_ts)

    def _extract_keywords(self, text: str) -> List[str]:
        tokens = _TOKEN_PATTERN.findall(text)
        keywords = []
        for token in tokens:
            normalized = token.casefold()
            if normalized in _STOPWORDS or len(normalized) < 2:
                continue
            keywords.append(normalized)
        return keywords


__all__ = ["BotResponse", "FacilitatorBrain"]
