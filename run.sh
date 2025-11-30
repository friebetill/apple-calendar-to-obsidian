#!/bin/bash

# Apple Calendar to Obsidian - Run Script
# Converts Apple Calendar events to Obsidian Daily Notes

echo "📅 Apple Calendar to Obsidian - Starting..."
echo "============================================"
echo ""

# Change to script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check if config exists
if [ ! -f "python/config.json" ]; then
    echo "❌ config.json nicht gefunden!"
    echo "Bitte erstelle config.json basierend auf config.json.example:"
    echo "  cd python"
    echo "  cp config.json.example config.json"
    echo "  vim config.json  # Passe obsidian_vault_path an"
    exit 1
fi

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "📦 Erstelle virtuelle Umgebung..."
    python3 -m venv venv
    source venv/bin/activate
    pip install --no-user -r python/requirements.txt
else
    source venv/bin/activate
fi

# Run converter script
cd python
python convert_calendar.py

# Check exit code
if [ $? -eq 0 ]; then
    echo ""
    echo "============================================"
    echo "✅ Erfolgreich abgeschlossen!"
    echo ""
    echo "📍 Öffne Obsidian um deine Calendar Notes zu sehen"
else
    echo ""
    echo "============================================"
    echo "❌ Fehler beim Ausführen"
    echo ""
    echo "Troubleshooting:"
    echo "1. Prüfe Kalender-Berechtigungen in Systemeinstellungen → Datenschutz → Kalender"
    echo "2. Stelle sicher, dass pyobjc installiert ist: pip install -r requirements.txt"
    echo "3. Validiere config.json"
    exit 1
fi

