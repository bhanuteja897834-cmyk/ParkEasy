from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from app.services import demand_ranking_service as service


def make_buckets(occupancies):
    base_time = datetime(2026, 12, 13, tzinfo=timezone.utc)

    return [
        {
            "hour_index": hour,
            "start_time": base_time + timedelta(hours=hour),
            "end_time": base_time + timedelta(hours=hour + 1),
            "occupied_slots": occupancy,
        }
        for hour, occupancy in enumerate(occupancies)
    ]


def patch_occupancy(monkeypatch, occupancies):
    buckets = make_buckets(occupancies)

    fake_build = MagicMock(return_value=(buckets, None))

    monkeypatch.setattr(
        service,
        "build_hourly_occupancy",
        fake_build,
    )

    return fake_build, buckets


@pytest.mark.parametrize("algorithm", ["merge", "quick"])
def test_ranks_highest_occupancy_first_and_breaks_ties_by_earlier_hour(
    monkeypatch,
    algorithm,
):
    occupancies = [2, 5, 5, 1, 3] + [0] * 19
    patch_occupancy(monkeypatch, occupancies)

    result = service.rank_peak_hours(
        MagicMock(),
        1,
        datetime(2026, 12, 13, tzinfo=timezone.utc),
        algorithm=algorithm,
    )

    assert [item["hour_index"] for item in result[:5]] == [1, 2, 4, 0, 3]
    assert [item["occupied_slots"] for item in result[:5]] == [5, 5, 3, 2, 1]


def test_respects_result_limit(monkeypatch):
    occupancies = list(range(24))
    patch_occupancy(monkeypatch, occupancies)

    result = service.rank_peak_hours(
        MagicMock(),
        1,
        datetime(2026, 12, 13, tzinfo=timezone.utc),
        limit=3,
    )

    assert len(result) == 3
    assert [item["occupied_slots"] for item in result] == [23, 22, 21]


@pytest.mark.parametrize("limit", [0, 25])
def test_rejects_invalid_limit(monkeypatch, limit):
    fake_build, _ = patch_occupancy(monkeypatch, [0] * 24)

    with pytest.raises(ValueError, match="Limit must be between 1 and 24"):
        service.rank_peak_hours(
            MagicMock(),
            1,
            datetime(2026, 12, 13, tzinfo=timezone.utc),
            limit=limit,
        )

    fake_build.assert_not_called()


def test_rejects_unsupported_algorithm(monkeypatch):
    fake_build, _ = patch_occupancy(monkeypatch, [0] * 24)

    with pytest.raises(ValueError, match="Algorithm must be 'merge' or 'quick'"):
        service.rank_peak_hours(
            MagicMock(),
            1,
            datetime(2026, 12, 13, tzinfo=timezone.utc),
            algorithm="heap",
        )

    fake_build.assert_not_called()


def test_default_algorithm_uses_merge_sort(monkeypatch):
    patch_occupancy(monkeypatch, [1, 4, 2] + [0] * 21)

    quick_sort_mock = MagicMock(
        side_effect=AssertionError("Quick Sort should not be used by default")
    )

    monkeypatch.setattr(service, "quick_sort", quick_sort_mock)

    result = service.rank_peak_hours(
        MagicMock(),
        1,
        datetime(2026, 12, 13, tzinfo=timezone.utc),
    )

    assert result[0]["hour_index"] == 1
    quick_sort_mock.assert_not_called()


def test_passes_arguments_to_occupancy_service(monkeypatch):
    fake_build, _ = patch_occupancy(monkeypatch, [0] * 24)

    db = MagicMock()
    start = datetime(2026, 12, 13, tzinfo=timezone.utc)

    service.rank_peak_hours(
        db,
        lot_id=7,
        start_time=start,
        limit=5,
        algorithm="quick",
    )

    fake_build.assert_called_once_with(
        db=db,
        lot_id=7,
        start_time=start,
    )
