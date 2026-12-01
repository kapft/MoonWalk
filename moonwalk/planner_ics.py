"""Exchange supported event records with iCalendar files."""

import datetime as dt

from icalendar import Alarm, Calendar, Event

from .data import new_id
from .planner_data import REPEATS, clock_text, event_minutes


def read_calendar(path, seen):
    calendar = Calendar.from_ical(path.read_bytes())
    records = []
    skipped = 0
    for item in calendar.walk("VEVENT"):
        uid = str(item.get("UID", ""))
        recurrence = item.get("RRULE", {})
        freq = str(recurrence.get("FREQ", ["none"])[0]).lower() if isinstance(recurrence, dict) else ""
        if (
            (uid and uid in seen)
            or freq not in REPEATS
            or (set(recurrence) - {"FREQ"})
            or any(key in item for key in ("RDATE", "EXDATE", "RECURRENCE-ID"))
        ):
            skipped += 1
            continue
        try:
            start = item.decoded("DTSTART")
            duration = item.decoded("DURATION", None)
            end = item.decoded("DTEND", start + duration if duration is not None else None)
            all_day = not isinstance(start, dt.datetime)
            if all_day:
                day = start
                if end not in (None, day + dt.timedelta(days=1)):
                    raise ValueError("Multi-day event")
                first, last = 0, 1440
            else:
                if start.tzinfo is not None:
                    start = start.astimezone()
                if isinstance(end, dt.datetime) and end.tzinfo is not None:
                    end = end.astimezone()
                day = start.date()
                first = start.hour * 60 + start.minute
                if end is None:
                    last = min(1440, first + 60)
                elif end.date() == day:
                    last = end.hour * 60 + end.minute
                elif end.date() == day + dt.timedelta(days=1) and end.time() == dt.time():
                    last = 1440
                else:
                    raise ValueError("Multi-day event")
                if last <= first:
                    raise ValueError("Invalid interval")
        except (TypeError, ValueError, AttributeError, KeyError, OverflowError):
            skipped += 1
            continue

        reminder = None
        for alarm in item.walk("VALARM"):
            trigger = alarm.decoded("TRIGGER", None)
            if isinstance(trigger, dt.timedelta) and trigger <= dt.timedelta():
                if str(alarm["TRIGGER"].params.get("RELATED", "START")).upper() == "START":
                    reminder = int(-trigger.total_seconds() // 60)
                    break
        record = {
            "id": new_id(), "title": str(item.get("SUMMARY", "")), "date": day.isoformat(),
            "time": clock_text(first), "end": clock_text(last), "all_day": all_day, "repeat": freq,
            "description": str(item.get("DESCRIPTION", "")), "location": str(item.get("LOCATION", "")),
            "link": str(item.get("URL", "")), "color": str(item.get("COLOR", "")),
            "category": str(item.get("X-MOONWALK-CATEGORY", "personal")), "reminder": reminder,
        }
        if uid:
            record["uid"] = uid
            seen.add(uid)
        records.append(record)
    return records, skipped


def write_calendar(path, records):
    calendar = Calendar()
    calendar.add("prodid", "-//MoonWalk//Planner//EN")
    calendar.add("version", "2.0")
    timestamp = dt.datetime.now(dt.timezone.utc)
    for record in records:
        day = dt.date.fromisoformat(record["date"])
        origin = dt.datetime.combine(day, dt.time())
        start, end = event_minutes(record)
        item = Event()
        item.add("uid", record.get("uid") or f"{record['id']}@moonwalk")
        item.add("dtstamp", timestamp)
        item.add("summary", record["title"])
        item.add("dtstart", day if record.get("all_day") else origin + dt.timedelta(minutes=start))
        item.add("dtend", day + dt.timedelta(days=1) if record.get("all_day") else
                 origin + dt.timedelta(minutes=end))
        for field, key in (("description", "description"), ("location", "location"), ("url", "link"),
                           ("color", "color"), ("x-moonwalk-category", "category")):
            if record.get(key):
                item.add(field, record[key])
        if record.get("repeat") in REPEATS[1:]:
            item.add("rrule", {"freq": record["repeat"].upper()})
        if isinstance(record.get("reminder"), int):
            alarm = Alarm()
            alarm.add("action", "DISPLAY")
            alarm.add("description", record["title"])
            alarm.add("trigger", -dt.timedelta(minutes=record["reminder"]))
            item.add_component(alarm)
        calendar.add_component(item)
    path.write_bytes(calendar.to_ical())
