import os
import json
import time
import requests
from dotenv import load_dotenv, find_dotenv


def format_trade_plan(entry: dict) -> str:
    return (
        "🧭 **Trade Plan** {sym} ({tf})\n".format(sym=entry.get('symbol'), tf=entry.get('interval')) +
        "**Direction:** {d}\n".format(d=entry.get('direction')) +
        "**Entry Zone:** {lo} — {hi} (current: {now})\n".format(
            lo=entry.get('entry_zone_low'), hi=entry.get('entry_zone_high'), now=entry.get('entry_price')
        ) +
        "**Stop Loss:** {sl}\n".format(sl=entry.get('stop_loss')) +
        "**Take Profit 1:** {tp1}\n".format(tp1=entry.get('take_profit_1')) +
        "**Take Profit 2:** {tp2}\n".format(tp2=entry.get('take_profit_2')) +
        "**Risk/Reward:** {rr1} / {rr2}\n".format(rr1=entry.get('rr1'), rr2=entry.get('rr2')) +
        "**Position Size:** {size}\n".format(size=entry.get('position_size')) +
        "**Risk Amount:** ${risk}\n".format(risk=entry.get('risk_amount')) +
        "**ATR (volatility):** {atr}".format(atr=entry.get('atr'))
    )


def format_signal(entry: dict) -> str:
    return (
        "🚀 Signal {sym} ({tf})\n".format(sym=entry.get('symbol'), tf=entry.get('interval')) +
        "Direction: {d}\n".format(d=entry.get('direction')) +
        "Entry: {lo} — {hi} (now: {now})\n".format(
            lo=entry.get('entry_zone_low'), hi=entry.get('entry_zone_high'), now=entry.get('entry_price')
        ) +
        "SL: {sl} | TP1/TP2: {tp1} / {tp2}\n".format(sl=entry.get('stop_loss'), tp1=entry.get('take_profit_1'), tp2=entry.get('take_profit_2')) +
        "RR: {rr1} / {rr2} | p_hit: {p}%".format(rr1=entry.get('rr1'), rr2=entry.get('rr2'), p=entry.get('p_hit_tp1'))
    )


def send_message(token: str, chat_id: str, text: str):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    resp = requests.post(
        url,
        json={"chat_id": chat_id, "text": text},
        timeout=10,
        proxies={}
    )
    resp.raise_for_status()
    data = resp.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram API error: {data}")


def main():
    # Load env from nearest .env (project root) and also from telegram bot folder if present
    load_dotenv(find_dotenv(usecwd=True))
    bot_env_path = os.path.join(os.getcwd(), "telegram_bot", "telegram-bot", ".env")
    if os.path.exists(bot_env_path):
        load_dotenv(bot_env_path, override=True)
    # Ensure no proxies for Telegram
    for k in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"]:
        os.environ.pop(k, None)
    queue_dir = os.getenv("TELEGRAM_QUEUE_PATH") or os.path.join(os.getcwd(), "telegram_queue")
    token = (
        os.getenv("TELEGRAM_BOT_TOKEN")
        or os.getenv("BOT_TOKEN")
        or os.getenv("TELEGRAM_TOKEN")
    )
    chat_id = (
        os.getenv("TELEGRAM_CHAT_ID")
        or os.getenv("ADMIN_CHAT_ID")
        or os.getenv("CHAT_ID")
    )

    if not token or not chat_id:
        print("Missing Telegram credentials in env (.env). Expected TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID (or aliases).")
        return 1
    
    print(f"Queue dir: {queue_dir}")
    print(f"Token: {token[:10]}... Chat ID: {chat_id}")

    if not os.path.isdir(queue_dir):
        print(f"Queue dir not found: {queue_dir}")
        return 0

    files = sorted([f for f in os.listdir(queue_dir) if f.endswith('.json')])
    for fname in files:
        fpath = os.path.join(queue_dir, fname)
        try:
            with open(fpath, 'r') as f:
                entry = json.load(f)
            etype = entry.get('type', 'signal')
            if etype == 'trade_plan':
                text = format_trade_plan(entry)
            elif etype == 'daily_report':
                text = entry.get('text', 'Daily report')
            else:
                text = format_signal(entry)
            send_message(token, chat_id, text)
            os.remove(fpath)
            print(f"Sent and removed {fname}")
        except Exception as e:
            print(f"Failed {fname}: {e}")
            continue

    return 0


if __name__ == "__main__":
    raise SystemExit(main())


