from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

log = logging.getLogger("sync-worker.resilience")


@dataclass
class CircuitBreaker:
    failure_threshold: int = 5
    recovery_timeout_sec: float = 30.0
    failures: int = 0
    opened_at: float | None = None

    def allow(self) -> bool:
        if self.opened_at is None:
            return True
        if time.monotonic() - self.opened_at >= self.recovery_timeout_sec:
            log.info("circuit breaker half-open: probe allowed")
            return True
        return False

    def record_success(self) -> None:
        self.failures = 0
        self.opened_at = None

    def record_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.failure_threshold and self.opened_at is None:
            self.opened_at = time.monotonic()
            log.warning(
                "circuit breaker opened after %s failures",
                self.failures,
            )


@dataclass
class RetryPolicy:
    max_attempts: int = 3
    base_delay_sec: float = 1.0
    max_delay_sec: float = 8.0


def run_with_retry(
    operation,
    *,
    policy: RetryPolicy,
    breaker: CircuitBreaker,
) -> None:
    if not breaker.allow():
        log.warning("circuit breaker open, skip tick")
        return

    delay = policy.base_delay_sec
    for attempt in range(1, policy.max_attempts + 1):
        try:
            operation()
            breaker.record_success()
            return
        except Exception as exc:
            breaker.record_failure()
            if attempt >= policy.max_attempts:
                log.warning(
                    "operation failed after %s attempts: %s",
                    policy.max_attempts,
                    exc,
                )
                return
            log.warning(
                "operation failed (attempt %s/%s): %s; retry in %.1fs",
                attempt,
                policy.max_attempts,
                exc,
                delay,
            )
            time.sleep(delay)
            delay = min(delay * 2, policy.max_delay_sec)
