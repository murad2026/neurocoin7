#!/bin/bash
# Скрипт для установки автоматизации NeuroCoin через LaunchAgents

set -e

PROJECT_DIR="/Users/mg2-152/neurocoin7"
LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"

echo "🚀 Setting up NeuroCoin automation..."

# Создаем директорию для логов
mkdir -p "$PROJECT_DIR/logs"

# Копируем plist файлы в LaunchAgents
echo "📁 Installing LaunchAgents..."
cp "$PROJECT_DIR/automation/com.neurocoin.api.plist" "$LAUNCH_AGENTS_DIR/"
cp "$PROJECT_DIR/automation/com.neurocoin.telegram.plist" "$LAUNCH_AGENTS_DIR/"
cp "$PROJECT_DIR/automation/com.neurocoin.outcomes.plist" "$LAUNCH_AGENTS_DIR/"
cp "$PROJECT_DIR/automation/com.neurocoin.dailyreport.plist" "$LAUNCH_AGENTS_DIR/"
cp "$PROJECT_DIR/automation/com.neurocoin.quality.plist" "$LAUNCH_AGENTS_DIR/"

# Загружаем сервисы
echo "⚡ Loading services..."
launchctl load "$LAUNCH_AGENTS_DIR/com.neurocoin.api.plist"
launchctl load "$LAUNCH_AGENTS_DIR/com.neurocoin.telegram.plist"
launchctl load "$LAUNCH_AGENTS_DIR/com.neurocoin.outcomes.plist"
launchctl load "$LAUNCH_AGENTS_DIR/com.neurocoin.dailyreport.plist"
launchctl load "$LAUNCH_AGENTS_DIR/com.neurocoin.quality.plist"

echo "✅ Automation setup complete!"
echo ""
echo "Services installed:"
echo "• API Server (com.neurocoin.api) - Always running"
echo "• Telegram Worker (com.neurocoin.telegram) - Every 30 seconds"
echo "• Outcomes Evaluator (com.neurocoin.outcomes) - Every 5 minutes (4h window)"
echo "• Daily Report (com.neurocoin.dailyreport) - Daily at 9:00 AM"
echo "• Quality Plans (com.neurocoin.quality) - 3x daily (8:00, 14:00, 20:00)"
echo ""
echo "Logs location: $PROJECT_DIR/logs/"
echo "To check status: launchctl list | grep neurocoin"
echo "To stop all: ./stop_automation.sh"
