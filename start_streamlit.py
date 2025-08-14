#!/usr/bin/env python3
"""
Универсальный запуск Streamlit с обработкой PORT
"""
import os
import sys
import subprocess

def main():
    # Получаем порт с fallback
    try:
        port = int(os.getenv('PORT', 8501))
    except (ValueError, TypeError):
        port = 8501  # fallback для Streamlit
    
    # Команда запуска Streamlit
    cmd = [
        sys.executable, "-m", "streamlit", "run", "streamlit_app.py",
        "--server.port", str(port),
        "--server.address", "0.0.0.0",
        "--server.headless", "true",
        "--server.enableCORS", "false"
    ]
    
    print(f"🚀 Starting Streamlit on port {port}")
    print(f"Command: {' '.join(cmd)}")
    
    # Запускаем Streamlit
    subprocess.run(cmd)

if __name__ == "__main__":
    main()
