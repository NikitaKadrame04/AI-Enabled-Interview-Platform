from app.throttle import LoginThrottle


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def make(clock):
    return LoginThrottle(max_attempts=5, window_seconds=600, lock_seconds=600, clock=clock)


def test_locks_after_max_failures():
    clock = FakeClock()
    throttle = make(clock)
    for _ in range(4):
        throttle.record_failure("a@example.com")
    assert throttle.locked_for("a@example.com") == 0
    throttle.record_failure("a@example.com")
    assert throttle.locked_for("a@example.com") > 0
    assert throttle.locked_for("other@example.com") == 0


def test_lock_expires():
    clock = FakeClock()
    throttle = make(clock)
    for _ in range(5):
        throttle.record_failure("a@example.com")
    clock.now += 601
    assert throttle.locked_for("a@example.com") == 0


def test_reset_clears_failures():
    clock = FakeClock()
    throttle = make(clock)
    for _ in range(4):
        throttle.record_failure("a@example.com")
    throttle.reset("a@example.com")
    throttle.record_failure("a@example.com")
    assert throttle.locked_for("a@example.com") == 0


def test_old_failures_do_not_count():
    clock = FakeClock()
    throttle = make(clock)
    for _ in range(4):
        throttle.record_failure("a@example.com")
    clock.now += 601  # outside the 10-minute window
    throttle.record_failure("a@example.com")
    assert throttle.locked_for("a@example.com") == 0