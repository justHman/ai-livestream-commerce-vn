"""The sole approved opening must be retried on a TTS outage and must fail the session
once the retries are spent, instead of leaving a live stream silent until the READY TTL."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from backend.application.clients.tts.self_hosted import TTSClientError
from . import test_approved_speech_active as speech_tests

case_factory = speech_tests.case_factory
OPENING_ID = "opening-1"


async def next_queued(co, sid):
    async with asyncio.timeout(2):
        while not co._speech_queue[sid]:
            await asyncio.sleep(0.01)
    return co._speech_queue[sid].popleft()


@pytest.mark.asyncio
async def test_dead_tts_retries_the_opening_then_fails_the_session(case_factory, monkeypatch):
    case = await case_factory()
    co = case.d.coordinator
    failed = []
    monitor = SimpleNamespace(
        fail=lambda sid, exc, token: failed.append((sid, type(exc))), tick=lambda *args: None
    )
    monkeypatch.setattr(co, "runtime_failures", monitor)

    def dead(chunk, **kwargs):
        raise TTSClientError("self-host TTS failed: transport/deadline failure")
        yield  # pragma: no cover - makes this a generator like the real client

    case.tts.stream_audio = dead
    co.activate_approved(case.sid, OPENING_ID, await case.d.approved_speech.resolve(case.sid))

    for attempt in range(co.TTS_MAX_CONSECUTIVE_FAILURES):
        turn = await next_queued(co, case.sid)
        assert turn.turn_id == OPENING_ID
        assert failed == [], f"failed after only {attempt} attempts"
        await co._maybe_speak(case.sid, turn)

    assert failed == [(case.sid, TTSClientError)]
    await asyncio.sleep(0.1)
    assert not co._speech_queue[case.sid], "no further retry once the session failed"
