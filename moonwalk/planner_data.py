"""Calendar records and recurrence, independent of the interface."""

import datetime as dt


CATEGORIES = {
    "personal": "#5086dc", "work": "#7761cf", "study": "#368c81",
    "appointment": "#ab653d", "birthday": "#af518b", "reminder": "#a68030",
    "other": "#62758b",
}
REPEATS = ("none", "daily", "weekly", "monthly", "yearly")


def clock_text(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def clock_minutes(value, default=540):
    try:
        if value == "24:00":
            return 1440
        time = dt.time.fromisoformat(value)
        return time.hour * 60 + time.minute
    except (TypeError, ValueError):
        return default


def event_minutes(event):
    start = min(1439, clock_minutes(event.get("time")))
    end = clock_minutes(event.get("end"), min(1440, start + 60))
    return start, min(1440, max(start + 1, end))


def occurrences(events, first, last):
    """Yield each displayed date along with its editable source record."""
    result = []
    for event in events:
        try:
            origin = dt.date.fromisoformat(event.get("date", ""))
        except (ValueError, TypeError):
            continue
        repeat = event.get("repeat")
        day = max(first, origin)
        if repeat not in REPEATS[1:]:
            if first <= origin <= last:
                result.append((origin, event))
            continue
        while day <= last:
            matches = (
                repeat == "daily"
                or (repeat == "weekly" and day.weekday() == origin.weekday())
                or (repeat == "monthly" and day.day == origin.day)
                or (repeat == "yearly" and (day.month, day.day) == (origin.month, origin.day))
            )
            if matches:
                result.append((day, event))
            day += dt.timedelta(days=1)
    return sorted(result, key=lambda entry: (
        entry[0], not entry[1].get("all_day"), event_minutes(entry[1])[0], entry[1]["title"].casefold()
    ))


def place_events(events):
    """Assign columns to overlapping intervals, sharing width within a group."""
    group = []
    ends = []
    for event in sorted(events, key=lambda event: event_minutes(event)):
        start, end = event_minutes(event)
        if ends and start >= max(ends):
            yield from ((entry, lane, len(ends)) for entry, lane in group)
            group, ends = [], []
        lane = next((index for index, value in enumerate(ends) if value <= start), len(ends))
        if lane == len(ends):
            ends.append(end)
        else:
            ends[lane] = end
        group.append((event, lane))
    yield from ((entry, lane, len(ends)) for entry, lane in group)
