from dataclasses import dataclass
from datetime import date, datetime, time, timedelta


@dataclass(frozen=True)
class DateRange:
    date_from: date | None
    date_to: date | None

    @property
    def is_open(self) -> bool:
        return self.date_from is None and self.date_to is None

    @property
    def single_day(self) -> date | None:
        return self.date_from if self.date_from == self.date_to else None

    def bounds(self) -> tuple[datetime | None, datetime | None]:
        start = _day_start(self.date_from) if self.date_from is not None else None
        end = _day_start(self.date_to + timedelta(days=1)) if self.date_to is not None else None
        return start, end


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time.min)
