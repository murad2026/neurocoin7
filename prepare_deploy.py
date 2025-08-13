#!/usr/bin/env python3
"""
Скрипт подготовки проекта к деплою на Render
"""
import os
import shutil
import json

def create_deploy_package():
    """Создает пакет для деплоя, исключая ненужные файлы"""
    
    # Файлы и папки для исключения
    exclude_patterns = [
        '__pycache__',
        '.git',
        '.venv',
        'venv',
        '*.pyc',
        '*.pyo',
        '.DS_Store',
        'logs/',
        'models/',  # ML модели слишком большие для деплоя
        'automation/',  # LaunchAgents не нужны на Render
        '*.log',
        'users.json',  # Локальные пользователи
        'telegram_queue/*.json'  # Старые сообщения
    ]
    
    print("📦 Preparing deployment package...")
    
    # Проверяем наличие ключевых файлов
    required_files = [
        'requirements.txt',
        'Dockerfile', 
        'render.yaml',
        'app/app.py',
        'app/db.py'
    ]
    
    missing = []
    for file in required_files:
        if not os.path.exists(file):
            missing.append(file)
    
    if missing:
        print(f"❌ Missing required files: {missing}")
        return False
    
    print("✅ All required files present")
    
    # Создаем .dockerignore
    dockerignore_content = """
__pycache__
*.pyc
*.pyo
.git
.venv
venv
.DS_Store
logs/
models/
automation/
*.log
users.json
telegram_queue/*.json
.env.local
"""
    
    with open('.dockerignore', 'w') as f:
        f.write(dockerignore_content.strip())
    
    print("✅ Created .dockerignore")
    
    # Создаем .gitignore если его нет
    gitignore_content = """
__pycache__/
*.pyc
*.pyo
.env
.env.local
logs/
telegram_queue/*.json
users.json
data/signals.db
reports/
.DS_Store
"""
    
    if not os.path.exists('.gitignore'):
        with open('.gitignore', 'w') as f:
            f.write(gitignore_content.strip())
        print("✅ Created .gitignore")
    
    # Создаем пустые директории для Render
    os.makedirs('data', exist_ok=True)
    os.makedirs('logs', exist_ok=True) 
    os.makedirs('reports', exist_ok=True)
    os.makedirs('telegram_queue', exist_ok=True)
    
    # Создаем .gitkeep файлы для пустых директорий
    for dir_name in ['logs', 'reports', 'telegram_queue']:
        gitkeep_path = os.path.join(dir_name, '.gitkeep')
        if not os.path.exists(gitkeep_path):
            with open(gitkeep_path, 'w') as f:
                f.write('')
    
    print("✅ Created directory structure")
    
    # Проверяем переменные окружения
    env_vars = [
        'TELEGRAM_BOT_TOKEN',
        'TELEGRAM_CHAT_ID'
    ]
    
    print("\n🔑 Environment variables to set in Render:")
    for var in env_vars:
        value = os.getenv(var)
        if value:
            print(f"  {var}: {value[:10]}... (set)")
        else:
            print(f"  {var}: NOT SET ⚠️")
    
    print("\n📋 Deployment checklist:")
    print("1. ✅ Push code to GitHub repository")
    print("2. ✅ Create Render account and connect GitHub")
    print("3. ✅ Create new Blueprint and upload render.yaml")
    print("4. ✅ Set environment variables in Render dashboard")
    print("5. ✅ Deploy and monitor logs")
    
    print("\n🚀 Ready for deployment!")
    return True

if __name__ == "__main__":
    create_deploy_package()
