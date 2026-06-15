"""Tests for the per-token rate limiter."""
from app.services.token_service import TokenManager


def test_rate_limit_blocks_after_max_requests():
    tm = TokenManager()
    tm.MAX_REQUESTS = 3

    assert tm.check_rate_limit("tok") is True   # 1
    assert tm.check_rate_limit("tok") is True   # 2
    assert tm.check_rate_limit("tok") is True   # 3
    assert tm.check_rate_limit("tok") is False  # 4 -> over the limit


def test_rate_limit_is_per_token():
    tm = TokenManager()
    tm.MAX_REQUESTS = 1

    assert tm.check_rate_limit("token-a") is True
    assert tm.check_rate_limit("token-a") is False
    # A different token has its own independent budget.
    assert tm.check_rate_limit("token-b") is True
