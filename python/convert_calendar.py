#!/usr/bin/env python3
"""
Convert Apple Calendar events to Obsidian Daily Notes
Uses EventKit via pyobjc to access macOS Calendar directly.
"""

import json
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List

# EventKit imports
try:
    from EventKit import (
        EKEventStore,
        EKEntityTypeEvent,
        EKAuthorizationStatusAuthorized,
        EKAuthorizationStatusNotDetermined,
    )
    from Foundation import NSDate, NSCalendar, NSCalendarUnitYear, NSCalendarUnitMonth, NSCalendarUnitDay
except ImportError:
    print("❌ pyobjc-framework-EventKit not installed!")
    print("Run: pip install pyobjc-framework-EventKit")
    sys.exit(1)


class AppleCalendarConverter:
    def __init__(self, config_path: str = "config.json"):
        """Initialize converter with configuration."""
        self.config = self.load_config(config_path)
        self.event_store = EKEventStore.alloc().init()
        self.authorized = False

    def load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from JSON file."""
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return {
                "obsidian_vault_path": "~/Documents/ObsidianVault",
                "calendar_path": "4. Calendar",
                "days_before": 7,
                "days_after": 7,
            }

    def request_calendar_access(self) -> bool:
        """Request access to Calendar. Returns True if authorized."""
        # Check current authorization status
        status = EKEventStore.authorizationStatusForEntityType_(EKEntityTypeEvent)

        # Status 3 = FullAccess (macOS 14+), Status 1 = Authorized (older)
        if status == EKAuthorizationStatusAuthorized or status == 3:
            self.authorized = True
            return True

        if status == EKAuthorizationStatusNotDetermined or status == 0:
            # Request access
            print("📅 Requesting Calendar access...")
            print("   Please grant access in the system dialog.")

            # Use a blocking approach with completion handler
            import threading
            event = threading.Event()
            result = [False]

            def completion_handler(granted, error):
                result[0] = granted
                if error:
                    print(f"❌ Error requesting access: {error}")
                event.set()

            # Try the new macOS 14+ API first, fall back to older API
            try:
                self.event_store.requestFullAccessToEventsWithCompletion_(completion_handler)
            except AttributeError:
                # Fall back to older API for macOS < 14
                self.event_store.requestAccessToEntityType_completion_(
                    EKEntityTypeEvent, completion_handler
                )

            # Wait for user response (timeout after 60 seconds)
            event.wait(timeout=60)
            self.authorized = result[0]

            if not result[0]:
                print("")
                print("⚠️  Calendar access not granted.")
                print("   Please go to: System Settings → Privacy & Security → Calendars")
                print("   and grant access to 'Terminal' or 'Python'.")
                print("")
                print("   Then run this script again.")

            return result[0]

        # Access denied or restricted
        print("❌ Calendar access denied.")
        print("   Go to System Settings → Privacy & Security → Calendars")
        print("   and grant access to Terminal/Python.")
        return False

    def get_date_range(self) -> tuple[datetime, datetime]:
        """Get the date range to fetch events for."""
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        start_date = today - timedelta(days=self.config.get('days_before', 7))
        end_date = today + timedelta(days=self.config.get('days_after', 7) + 1)  # +1 to include end day
        return start_date, end_date

    def datetime_to_nsdate(self, dt: datetime) -> NSDate:
        """Convert Python datetime to NSDate."""
        return NSDate.dateWithTimeIntervalSince1970_(dt.timestamp())

    def nsdate_to_datetime(self, nsdate: NSDate) -> datetime:
        """Convert NSDate to Python datetime."""
        if nsdate is None:
            return None
        return datetime.fromtimestamp(nsdate.timeIntervalSince1970())

    def fetch_events(self, start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
        """Fetch all events from all calendars within the date range."""
        events = []

        # Get all calendars
        calendars = self.event_store.calendarsForEntityType_(EKEntityTypeEvent)
        if not calendars:
            print("⚠️  No calendars found")
            return events

        # Create predicate for date range
        start_nsdate = self.datetime_to_nsdate(start_date)
        end_nsdate = self.datetime_to_nsdate(end_date)

        predicate = self.event_store.predicateForEventsWithStartDate_endDate_calendars_(
            start_nsdate, end_nsdate, calendars
        )

        # Fetch events
        ek_events = self.event_store.eventsMatchingPredicate_(predicate)

        if not ek_events:
            return events

        for ek_event in ek_events:
            event_data = {
                'title': ek_event.title() or "Untitled",
                'start': self.nsdate_to_datetime(ek_event.startDate()),
                'end': self.nsdate_to_datetime(ek_event.endDate()),
                'all_day': ek_event.isAllDay(),
                'location': ek_event.location() or "",
                'notes': ek_event.notes() or "",
                'calendar': ek_event.calendar().title() if ek_event.calendar() else "Unknown",
                'calendar_color': self.get_calendar_color(ek_event.calendar()),
            }
            events.append(event_data)

        return events

    def get_calendar_color(self, calendar) -> str:
        """Get the calendar color as a hex string."""
        if calendar is None:
            return "#808080"
        try:
            color = calendar.color()
            if color:
                # Convert NSColor to hex
                r = int(color.redComponent() * 255)
                g = int(color.greenComponent() * 255)
                b = int(color.blueComponent() * 255)
                return f"#{r:02x}{g:02x}{b:02x}"
        except:
            pass
        return "#808080"

    def group_events_by_date(self, events: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Group events by their start date."""
        grouped = {}

        for event in events:
            date_key = event['start'].strftime("%Y-%m-%d")
            if date_key not in grouped:
                grouped[date_key] = []
            grouped[date_key].append(event)

        # Sort events within each day by start time
        for date_key in grouped:
            grouped[date_key].sort(key=lambda e: (e['all_day'], e['start']))

        return grouped

    def format_time(self, dt: datetime, all_day: bool = False) -> str:
        """Format time for display."""
        if all_day:
            return "All Day"
        return dt.strftime("%H:%M")

    def generate_daily_note(self, date_str: str, events: List[Dict[str, Any]]) -> str:
        """Generate markdown content for a single day."""
        date = datetime.strptime(date_str, "%Y-%m-%d")
        day_name = date.strftime("%A")

        note = f"""---
date: {date_str}
type: calendar
---

# Calendar - {date_str}

"""

        if not events:
            note += "*No events scheduled*\n"
        else:
            # Separate all-day events and timed events
            all_day_events = [e for e in events if e['all_day']]
            timed_events = [e for e in events if not e['all_day']]

            if all_day_events:
                note += "## All Day\n\n"
                for event in all_day_events:
                    note += f"### {event['title']}\n\n"
                    note += f"- **Calendar:** {event['calendar']}\n"
                    if event['location']:
                        note += f"- **Location:** {event['location']}\n"
                    if event['notes']:
                        # Truncate long notes
                        notes_preview = event['notes'][:200]
                        if len(event['notes']) > 200:
                            notes_preview += "..."
                        note += f"- **Notes:** {notes_preview}\n"
                    note += "\n"

            if timed_events:
                note += "## Events\n\n"
                for event in timed_events:
                    start_time = self.format_time(event['start'])
                    end_time = self.format_time(event['end'])
                    note += f"### {start_time} - {end_time} | {event['title']}\n\n"
                    note += f"- **Calendar:** {event['calendar']}\n"
                    if event['location']:
                        note += f"- **Location:** {event['location']}\n"
                    if event['notes']:
                        # Truncate long notes
                        notes_preview = event['notes'][:200]
                        if len(event['notes']) > 200:
                            notes_preview += "..."
                        note += f"- **Notes:** {notes_preview}\n"
                    note += "\n"

        note += f"""---
*Auto-generated from Apple Calendar • {datetime.now().strftime("%Y-%m-%d %H:%M")}*
"""

        return note

    def convert(self):
        """Main conversion method."""
        print("📅 Apple Calendar → Obsidian Converter")
        print("=" * 60)

        # Request calendar access
        if not self.request_calendar_access():
            return

        print("✅ Calendar access granted")

        # Get date range
        start_date, end_date = self.get_date_range()
        print(f"📆 Date range: {start_date.strftime('%Y-%m-%d')} to {(end_date - timedelta(days=1)).strftime('%Y-%m-%d')}")

        # Fetch events
        print("📥 Fetching events...")
        events = self.fetch_events(start_date, end_date)
        print(f"✅ Found {len(events)} event(s)")

        # Group by date
        grouped_events = self.group_events_by_date(events)

        # Prepare output directory
        vault_path = Path(self.config['obsidian_vault_path']).expanduser()
        calendar_path = vault_path / self.config.get('calendar_path', '4. Calendar')
        calendar_path.mkdir(parents=True, exist_ok=True)

        # Generate notes for each day in the range
        current_date = start_date
        files_created = 0

        while current_date < end_date:
            date_str = current_date.strftime("%Y-%m-%d")
            day_events = grouped_events.get(date_str, [])

            note_content = self.generate_daily_note(date_str, day_events)

            filename = f"{date_str}.md"
            note_path = calendar_path / filename

            with open(note_path, 'w', encoding='utf-8') as f:
                f.write(note_content)

            files_created += 1
            event_count = len(day_events)
            status = f"({event_count} event{'s' if event_count != 1 else ''})" if event_count > 0 else "(no events)"
            print(f"  📝 {filename} {status}")

            current_date += timedelta(days=1)

        print("\n" + "=" * 60)
        print(f"🎉 Done! Created {files_created} calendar notes.")
        print(f"📂 Location: {calendar_path}")


def main():
    converter = AppleCalendarConverter()
    converter.convert()


if __name__ == "__main__":
    main()

