"""Unit tests cho Bonus B1: StickyRouter (canary giữ nguyên bundle theo session)."""

from lab.canary import StickyRouter


def _find_session_in_range(router: StickyRouter, low: int, high: int, prefix: str = "sess") -> str:
    for i in range(10_000):
        sid = f"{prefix}-{i}"
        if low <= router.bucket(sid) < high:
            return sid
    raise AssertionError(f"Không tìm được session có bucket trong [{low}, {high})")


def test_sticky_assignment_survives_percent_ramp_up():
    """Tăng tỉ lệ canary 5% -> 25% -> 50% không được đổi cohort của session đang mở."""
    router = StickyRouter(salt="test-ramp")
    router.set_percent(5)

    # Session có bucket trong [5, 25): lúc 5% vào stable, nếu bốc thăm lại ở 25%/50% sẽ bị đổi sang canary.
    sid = _find_session_in_range(router, 5, 25, prefix="ticket")
    assert router.assign(sid) == "stable"

    router.set_percent(25)
    assert router.assign(sid) == "stable"

    router.set_percent(50)
    assert router.assign(sid) == "stable"


def test_abort_routes_new_sessions_to_stable_and_returns_sorted_canary_drain_list():
    """Khi abort: session mới vào stable, session canary cũ giữ nguyên để drain và trả về danh sách tăng dần."""
    router = StickyRouter(salt="test-abort")
    router.set_percent(50)

    c1 = _find_session_in_range(router, 0, 50, prefix="c-b")
    c2 = _find_session_in_range(router, 0, 50, prefix="c-a")
    s1 = _find_session_in_range(router, 50, 100, prefix="s-1")

    assert router.assign(c1) == "canary"
    assert router.assign(c2) == "canary"
    assert router.assign(s1) == "stable"

    draining = router.abort()
    assert router.aborted is True
    assert router.canary_percent == 0
    assert draining == sorted([c1, c2])

    # Session canary đang mở vẫn giữ nguyên bundle cũ cho tới khi đóng
    assert router.assign(c1) == "canary"
    assert router.assign(c2) == "canary"

    # Session mới hoàn toàn (dù bucket = 0) phải đi vào stable
    new_sid = _find_session_in_range(router, 0, 1, prefix="new")
    assert router.assign(new_sid) == "stable"


def test_end_session_releases_sticky_assignment():
    """Sau khi end_session, ticket mới dùng lại id có thể được gán theo cấu hình hiện tại."""
    router = StickyRouter(salt="test-end")
    router.set_percent(5)
    sid = _find_session_in_range(router, 5, 25, prefix="reopen")

    assert router.assign(sid) == "stable"
    router.end_session(sid)

    router.set_percent(30)
    assert router.assign(sid) == "canary"
