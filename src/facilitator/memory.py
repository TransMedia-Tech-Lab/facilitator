"""Conversation memory management for contextual facilitation."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Deque, Iterator, List, MutableMapping, Optional


@dataclass(slots=True)
class MessageRecord:
    """Normalized Slack message metadata."""

    channel: str
    user: str
    text: str
    ts: datetime
    thread_ts: Optional[str]


class ConversationMemory:
    """Keep a short rolling window of recent channel messages."""

    def __init__(self, retention: int = 30) -> None:
        self.retention = retention
        self._messages: MutableMapping[str, Deque[MessageRecord]] = defaultdict(deque)

    def add(self, record: MessageRecord) -> None:
        bucket = self._messages[record.channel]
        bucket.append(record)
        while len(bucket) > self.retention:
            bucket.popleft()

    def recent(self, channel: str, limit: Optional[int] = None) -> List[MessageRecord]:
        items = list(self._messages.get(channel, ()))
        if limit is None:
            return items
        return items[-limit:]

    def all_channels(self) -> Iterator[str]:
        return iter(self._messages.keys())


def slack_ts_to_datetime(ts: str | None) -> datetime:
    """Convert Slack timestamps to aware datetime objects."""

    if not ts:
        return datetime.now(tz=timezone.utc)
    return datetime.fromtimestamp(float(ts), tz=timezone.utc)


__all__ = ["ConversationMemory", "MessageRecord", "slack_ts_to_datetime"]
