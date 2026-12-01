
"""Analytics for normalized forensic timeline events."""

from collections import Counter
from datetime import datetime, timezone


class TimelineAnalytics:

    @staticmethod
    def normalize_timestamp(value):
        if isinstance(value, datetime):
            timestamp = value
        elif isinstance(value, (int, float)):
            timestamp = datetime.fromtimestamp(
                value,
                tz=timezone.utc,
            )
        elif isinstance(value, str):
            timestamp = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
        else:
            raise ValueError("Unsupported timestamp.")

        if timestamp.tzinfo is None:
            raise ValueError(
                "Timestamp must include a timezone."
            )

        return timestamp.astimezone(timezone.utc)

    def analyze(self, events):
        daily = Counter()
        hourly = Counter()
        categories = Counter()
        sources = Counter()

        timestamps = []
        invalid_events = 0

        for event in events:
            try:
                timestamp = self.normalize_timestamp(
                    event["timestamp"]
                )
            except (
                KeyError,
                ValueError,
                TypeError,
                OverflowError,
                OSError,
            ):
                invalid_events += 1
                continue

            timestamps.append(timestamp)

            daily[timestamp.date().isoformat()] += 1
            hourly[timestamp.hour] += 1

            categories[
                str(event.get("category") or "Unknown")
            ] += 1

            sources[
                str(event.get("source") or "Unknown")
            ] += 1

        return {
            "timezone": "UTC",
            "total_events": len(timestamps),
            "invalid_events": invalid_events,
            "first_event": (
                min(timestamps).isoformat()
                if timestamps else None
            ),
            "last_event": (
                max(timestamps).isoformat()
                if timestamps else None
            ),
            "daily_activity": dict(sorted(daily.items())),
            "hourly_activity": {
                hour: hourly[hour]
                for hour in range(24)
            },
            "event_categories": dict(
                categories.most_common()
            ),
            "event_sources": dict(
                sources.most_common()
            ),
            "peak_activity_date": (
                daily.most_common(1)[0][0]
                if daily else None
            ),
        }

    def filter_events(self, events, start, end):
        start = self.normalize_timestamp(start)
        end = self.normalize_timestamp(end)

        if start > end:
            raise ValueError("Invalid date range.")

        filtered = []

        for event in events:
            try:
                timestamp = self.normalize_timestamp(
                    event["timestamp"]
                )
            except (
                KeyError,
                ValueError,
                TypeError,
                OverflowError,
                OSError,
            ):
                continue

            if start <= timestamp <= end:
                filtered.append((timestamp, event))

        filtered.sort(key=lambda item: item[0])

        return [event for _, event in filtered]
