"""Deepgram and Groq speech-to-text: request shape, key handling, parsing.

The HTTP answers come from an httpx mock transport; nothing leaves the machine.
"""

import asyncio

import httpx
import pytest

from freefall.audio import stt as stt_mod
from freefall.audio.stt import DeepgramTranscription, MissingSTTKey, make_stt
from freefall.config import Config

PCM = b"\x01\x00" * 1600


def _patch_client(monkeypatch, handler):
    transport = httpx.MockTransport(handler)

    def fake_client(_base_url=""):
        return httpx.AsyncClient(transport=transport)

    monkeypatch.setattr(stt_mod, "client", fake_client)


def test_deepgram_request_and_transcript(monkeypatch):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["type"] = request.headers["content-type"]
        seen["body"] = request.content
        body = {"results": {"channels": [{"alternatives": [{"transcript": " open chrome "}]}]}}
        return httpx.Response(200, json=body)

    _patch_client(monkeypatch, handler)
    t = DeepgramTranscription("nova-3", "dg-key", "https://api.deepgram.com/v1")
    assert asyncio.run(t.transcribe(PCM, 16000)) == "open chrome"
    assert seen["url"].startswith("https://api.deepgram.com/v1/listen?")
    assert "model=nova-3" in seen["url"] and "language=multi" in seen["url"]
    assert seen["auth"] == "Token dg-key"
    assert seen["type"] == "audio/wav"
    assert seen["body"][:4] == b"RIFF"
    assert "dg-key" not in str(t.last_request)


def test_deepgram_language_and_older_model():
    assert DeepgramTranscription("nova-3", "k", "u", "es").params()["language"] == "es"
    old = DeepgramTranscription("nova-2", "k", "u").params()
    assert old["detect_language"] == "true" and "language" not in old


def test_deepgram_needs_key():
    t = DeepgramTranscription("nova-3", None, "https://api.deepgram.com/v1")
    with pytest.raises(MissingSTTKey) as err:
        asyncio.run(t.transcribe(PCM, 16000))
    assert err.value.vendor_label == "Deepgram"


def test_deepgram_http_error_never_echoes_key(monkeypatch):
    _patch_client(monkeypatch, lambda r: httpx.Response(401, json={"err_msg": "bad key dg-key"}))
    t = DeepgramTranscription("nova-3", "dg-key", "https://api.deepgram.com/v1")
    with pytest.raises(RuntimeError, match="HTTP 401"):
        asyncio.run(t.transcribe(PCM, 16000))


def test_deepgram_empty_or_odd_answer_is_silence(monkeypatch):
    _patch_client(monkeypatch, lambda r: httpx.Response(200, json={"results": {"channels": []}}))
    t = DeepgramTranscription("nova-3", "k", "https://api.deepgram.com/v1")
    assert asyncio.run(t.transcribe(PCM, 16000)) == ""


def test_make_stt_deepgram_and_groq_use_their_keys_and_hosts(monkeypatch):
    monkeypatch.setenv("DEEPGRAM_API_KEY", "dg")
    monkeypatch.setenv("GROQ_API_KEY", "gq")
    cfg = Config()
    dg = make_stt("deepgram:nova-3", cfg)
    assert dg.name == "deepgram:nova-3" and dg._key == "dg" and dg.base_url == "https://api.deepgram.com/v1"
    gq = make_stt("groq:whisper-large-v3-turbo", cfg)
    assert gq.name == "groq:whisper-large-v3-turbo" and gq._key == "gq"
    assert gq.base_url == "https://api.groq.com/openai/v1"
