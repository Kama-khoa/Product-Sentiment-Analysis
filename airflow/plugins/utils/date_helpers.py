from datetime import datetime, timedelta
from typing import List, Tuple


def get_date_range(days_back: int = 1) -> Tuple[str, str]:
    today = datetime.utcnow().date()
    start = today - timedelta(days=days_back)
    return start.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")


def get_yesterday() -> str:
    return (datetime.utcnow().date() - timedelta(days=1)).strftime("%Y-%m-%d")


def get_today() -> str:
    return datetime.utcnow().date().strftime("%Y-%m-%d")


def date_to_gcs_prefix(date_str: str) -> str:
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return dt.strftime("%Y/%m/%d")


def generate_date_list(start: str, end: str) -> List[str]:
    start_dt = datetime.strptime(start, "%Y-%m-%d")
    end_dt = datetime.strptime(end, "%Y-%m-%d")
    days = (end_dt - start_dt).days + 1
    return [(start_dt + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days)]


VN_HOLIDAYS = [
    "2024-01-01", "2024-02-08", "2024-02-09", "2024-02-10",
    "2024-02-11", "2024-02-12", "2024-04-18", "2024-04-30",
    "2024-05-01", "2024-09-02", "2024-09-03",
    "2025-01-01", "2025-01-28", "2025-01-29", "2025-01-30",
    "2025-01-31", "2025-02-01", "2025-04-07", "2025-04-30",
    "2025-05-01", "2025-09-02",
    "2026-01-01", "2026-02-17", "2026-02-18", "2026-02-19",
    "2026-02-20", "2026-02-21", "2026-04-27", "2026-04-30",
    "2026-05-01", "2026-09-02",
]


def is_vn_holiday(date_str: str) -> bool:
    return date_str in VN_HOLIDAYS
