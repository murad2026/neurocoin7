#!/bin/bash
# Скрипт для остановки автоматизации NeuroCoin

set -e

LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"

echo "🛑 Stopping NeuroCoin automation..."

# Выгружаем сервисы
echo "⏹️  Unloading services..."
launchctl unload "$LAUNCH_AGENTS_DIR/com.neurocoin.api.plist" 2>/dev/null || true
launchctl unload "$LAUNCH_AGENTS_DIR/com.neurocoin.telegram.plist" 2>/dev/null || true
launchctl unload "$LAUNCH_AGENTS_DIR/com.neurocoin.outcomes.plist" 2>/dev/null || true
launchctl unload "$LAUNCH_AGENTS_DIR/com.neurocoin.dailyreport.plist" 2>/dev/null || true
launchctl unload "$LAUNCH_AGENTS_DIR/com.neurocoin.quality.plist" 2>/dev/null || true

# Удаляем plist файлы
echo "🗑️  Removing LaunchAgents..."
rm -f "$LAUNCH_AGENTS_DIR/com.neurocoin.api.plist"
rm -f "$LAUNCH_AGENTS_DIR/com.neurocoin.telegram.plist"
rm -f "$LAUNCH_AGENTS_DIR/com.neurocoin.outcomes.plist"
rm -f "$LAUNCH_AGENTS_DIR/com.neurocoin.dailyreport.plist"
rm -f "$LAUNCH_AGENTS_DIR/com.neurocoin.quality.plist"

echo "✅ Automation stopped and removed!"
echo "To restart: ./setup_automation.sh"
