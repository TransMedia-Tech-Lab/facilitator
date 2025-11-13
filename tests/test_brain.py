from datetime import datetime, timezone

from facilitator.brain import FacilitatorBrain
from facilitator.memory import MessageRecord
from facilitator.settings import Settings


def build_settings(**overrides):
    defaults = dict(
        slack_bot_token="x",
        slack_signing_secret="y",
        min_engagement_gap_seconds=0,
        guidance_keywords=["?"],
        off_topic_keywords=["ランチ"],
    )
    defaults.update(overrides)
    return Settings(**defaults)


def test_guidance_is_generated_when_question_detected():
    settings = build_settings()
    brain = FacilitatorBrain(settings)
    brain.register_bot_user("B0")

    ts = "1710000000.0"
    response = brain.handle_stream_message(
        {
            "user": "U1",
            "channel": "C1",
            "text": "どう進める?",
            "ts": ts,
        }
    )

    assert response is not None
    assert "問題の芯" in response.text
    assert response.thread_ts == ts


def test_summary_contains_highlights_from_recent_messages():
    settings = build_settings(guidance_keywords=["__never__"])
    brain = FacilitatorBrain(settings)
    now = datetime.now(timezone.utc)

    for idx, text in enumerate(["仕様を整理する", "TODO: API設計", "確認事項をまとめる"]):
        record = MessageRecord(
            channel="C2",
            user=f"U{idx}",
            text=text,
            ts=now,
            thread_ts=None,
        )
        brain.memory.add(record)
        brain._channel_topics["C2"].update(brain._extract_keywords(text))  # type: ignore[attr-defined]

    summary = brain.build_summary("C2")

    assert "ハイライト" in summary
    assert "TODO" in summary


def test_off_topic_nudge_triggers_when_keywords_match():
    settings = build_settings(off_topic_keywords=["雑談"])
    brain = FacilitatorBrain(settings)
    brain.register_bot_user("B0")
    now = datetime.now(timezone.utc)

    focus_messages = ["API 設計", "API 仕様", "API テスト", "API ドキュメント"]
    for idx, text in enumerate(focus_messages):
        response = brain.handle_stream_message(
            {
                "user": f"UF{idx}",
                "channel": "C3",
                "text": text,
                "ts": str(1710000000.0 + idx),
            }
        )
        if response:
            # reset gap forcing next message to be processed
            brain._last_engagement["C3"] = now  # type: ignore[attr-defined]

    nudge = brain.handle_stream_message(
        {
            "user": "U9",
            "channel": "C3",
            "text": "雑談 ランチいこ",
            "ts": str(1710000100.0),
        }
    )

    assert nudge is not None
    assert "雑談" in nudge.text
