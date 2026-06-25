import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from bridge.redact import redact


def test_secrets_masked():
    assert "[SECRET]" in redact("token sk-abcd1234efgh5678ijkl", profile="secrets")
    assert "[CARD]" in redact("card 4111 1111 1111 1111", profile="secrets")
    assert "[OTP]" in redact("your otp is 482913", profile="secrets")


def test_no_false_positive_otp():
    assert "[OTP]" not in redact("the 2026 budget plan", profile="secrets")


def test_strict_adds_pii():
    assert "[EMAIL]" in redact("mail me at a@example.com", profile="strict")
    assert "[EMAIL]" not in redact("mail me at a@example.com", profile="secrets")


def test_off_is_noop():
    s = "sk-abcd1234efgh5678ijkl and a@example.com"
    assert redact(s, profile="off") == s


def test_empty_passthrough():
    assert redact("", profile="strict") == ""
    assert redact(None, profile="strict") is None
