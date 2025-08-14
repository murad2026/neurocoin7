"""
Генератор секретного ключа для Flask
"""
import secrets

if __name__ == "__main__":
    secret_key = secrets.token_urlsafe(32)
    print(f"Generated Flask Secret Key: {secret_key}")
    print(f"Add this to your .env file: FLASK_SECRET_KEY={secret_key}")
