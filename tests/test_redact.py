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


def test_ai_and_cloud_key_formats_masked():
    keys = [
        "sk-ant-api03-" + "A1b2C3d4E5f6G7h8I9j0" * 4 + "-xyzAA",          # Anthropic
        "sk-proj-" + "Ab12Cd34Ef56Gh78Ij90" * 3 + "_Kl-Mn",               # OpenAI project
        "sk-svcacct-" + "Ab12Cd34Ef56Gh78Ij90_-x",                        # OpenAI service account
        "sk_live_" + "51Hx9aBcDeFgHiJkLmNoPq",                            # Stripe
        "rk_test_" + "51Hx9aBcDeFgHiJkLmNoPq",
        "gho_" + "abcdefghijklmnopqrstuvwxyz0123456789",                  # GitHub OAuth
        "ghs_" + "abcdefghijklmnopqrstuvwxyz0123456789",
        "glpat-" + "abcdefghij1234567890",                                # GitLab
        "ASIA" + "ABCDEFGHIJKLMNOP",                                      # AWS STS
        "xoxe-" + "1-abcdefghij",                                         # Slack
        "ya29." + "a0AfH6SMBx1234567890abcdef",                           # Google OAuth
        "hf_" + "abcdefghijklmnopqrstuvwxyzABCDEF",                       # Hugging Face
        "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U",
    ]
    for k in keys:
        out = redact(f"note {k} end", profile="secrets")
        assert k[:12] not in out and "[SECRET]" in out, k


def test_private_key_block_masked():
    pem = "-----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXktdjEAAAAA\n-----END OPENSSH PRIVATE KEY-----"
    out = redact("key:\n" + pem + "\nafter", profile="secrets")
    assert "b3BlbnNz" not in out and out.endswith("[SECRET]\nafter")
    assert "b3BlbnNz" not in redact("-----BEGIN RSA PRIVATE KEY-----\nb3BlbnNz", profile="secrets")


def test_no_false_positive_on_hyphenated_words():
    for s in ("sk-learn-is-a-python-library", "task-force-assignment-list", "risk_live_testing_framework"):
        assert redact(s, profile="secrets") == s


def test_redaction_is_linear_on_adversarial_input():
    import time
    n = 256 * 1024
    payloads = ["a." * (n // 2), "(1" * (n // 2) + "a", "1 " * (n // 2), "sk-" * (n // 3), "xoxb-" * (n // 5),
                "eyJ" * (n // 3), "eyJ" + "a" * 20 + "." + "eyJ" * (n // 3), "glpat-" * (n // 6), "-----BEGIN PRIVATE KEY-----" * (n // 27), "Bearer " * (n // 7),
                "otp 1234 " * (n // 9), "a@" * (n // 2), "a@" + "a." * (n // 2) + "1"]
    for p in payloads:
        t = time.perf_counter()
        redact(p, profile="strict")
        assert time.perf_counter() - t < 1.0, p[:20]


def test_email_still_masked_in_strict():
    assert redact("x a.b-c+d@mail.example.co.jp y", profile="strict") == "x [EMAIL] y"
