import numpy as np

from review_decoder.domain.schemas import StatsResponse


def get_stats(calls: list[tuple[float, bool]]) -> StatsResponse:
    if not calls:
        return StatsResponse(
            total=0,
            successful=0,
            errors=0,
            p50_ms=None,
            p95_ms=None,
            p99_ms=None,
        )

    successful = sum(success for _, success in calls)
    times = [duration for duration, _ in calls]
    p50, p95, p99 = np.quantile(times, [0.5, 0.95, 0.99])

    return StatsResponse(
        total=len(calls),
        successful=successful,
        errors=len(calls) - successful,
        p50_ms=float(p50),
        p95_ms=float(p95),
        p99_ms=float(p99),
    )
