# Apple Calendar to Obsidian 📅 → 📝

Automatic import of Apple Calendar events into Obsidian daily notes.

## What It Does

- Reads events from **all** Apple Calendar calendars (iCloud, Exchange, local, etc.)
- Creates one markdown file per day in your Obsidian vault
- Configurable date range (default: 7 days before and after today)
- Handles all-day events and timed events separately
- Includes event details: title, time, calendar, location, notes

## 📊 Output Format

Each day gets a file like `2025-11-30.md`:

```markdown
---
date: 2025-11-30
type: calendar
---

# Calendar - 2025-11-30

## All Day

### Company Holiday
- **Calendar:** Work
- **Notes:** Office closed

## Events

### 09:00 - 10:00 | Team Meeting
- **Calendar:** Work
- **Location:** Zoom
- **Notes:** Weekly standup

### 14:00 - 15:30 | Doctor Appointment
- **Calendar:** Personal
- **Location:** Main Street 123
```

## 🚀 Setup

### 1. Install Dependencies

```bash
cd ~/Developer/Obsidian/apple-calendar-to-obsidian
pip install -r python/requirements.txt
```

### 2. Configure

```bash
cd python
cp config.json.example config.json
vim config.json  # or your preferred editor
```

Edit `config.json`:

```json
{
  "obsidian_vault_path": "/Users/YOUR_USERNAME/Documents/ObsidianVault",
  "calendar_path": "4. Calendar",
  "days_before": 7,
  "days_after": 7
}
```

### 3. Grant Calendar Access

On first run, macOS will ask for Calendar access permission. Grant it to allow the script to read your events.

If you accidentally denied access:
1. Go to **System Preferences → Privacy & Security → Calendars**
2. Enable access for Terminal (or your Python environment)

## 🚀 Usage

### Run Once

```bash
./run.sh
```

### Automate (Recommended)

Set up a cron job to run automatically:

```bash
crontab -e

# Add this line (runs daily at 8 AM):
0 8 * * * cd ~/Developer/Obsidian/apple-calendar-to-obsidian && ./run.sh
```

## ⚙️ Configuration Options

| Option | Description | Default |
|--------|-------------|---------|
| `obsidian_vault_path` | Path to your Obsidian vault | Required |
| `calendar_path` | Folder for calendar notes | `4. Calendar` |
| `days_before` | Days in the past to include | `7` |
| `days_after` | Days in the future to include | `7` |

## 📁 Project Structure

```
apple-calendar-to-obsidian/
├── python/
│   ├── convert_calendar.py   # Main converter script
│   ├── config.json.example   # Example configuration
│   └── requirements.txt      # Python dependencies
├── run.sh                    # Easy run script
├── README.md                 # This file
└── .gitignore
```

## 🔧 How It Works

```
Apple Calendar (macOS)
    ↓
EventKit API (via pyobjc)
    ↓
Python script reads events
    ↓
Converts to markdown
    ↓
Saves to: Obsidian vault/4. Calendar/
```

## 📋 Requirements

- **macOS** (uses native EventKit API)
- **Python 3.8+**
- **pyobjc-framework-EventKit**

## 🐛 Troubleshooting

**"Calendar access denied"**
- Go to System Preferences → Privacy & Security → Calendars
- Enable access for Terminal or your Python environment

**"pyobjc-framework-EventKit not installed"**
- Run: `pip install -r python/requirements.txt`

**No events appearing?**
- Check if your calendars are enabled in Calendar.app
- Verify the date range in config.json

**Wrong vault path?**
- Edit `python/config.json` with correct path

## 💡 Notes

- **Non-destructive**: Safe to run multiple times (overwrites existing files)
- **All calendars**: Syncs from all configured calendars
- **Recurring events**: Handled automatically by EventKit

---

**Status:** ✅ Working

