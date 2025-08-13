import streamlit as st
import pandas as pd
import json
import time

# Загрузка истории прогнозов
@st.cache_data
def load_history(path):
    with open(path, "r") as f:
        data = json.load(f)
    return pd.DataFrame(data)

# === Путь к файлу истории (приведено к общему имени) ===
HISTORY_FILE = "predictions_history.json"

# Основная загрузка данных
df = load_history(HISTORY_FILE)

# Преобразование времени
df["start_dt"] = df["timestamp_start"].apply(lambda x: pd.to_datetime(x, unit="s"))
# Безопасно обрабатываем timestamp_end
if "timestamp_end" in df.columns:
    df["end_dt"] = df["timestamp_end"].apply(lambda x: pd.to_datetime(x, unit="s"))
else:
    df["end_dt"] = df["timestamp_start"].apply(lambda x: pd.to_datetime(x, unit="s"))

df["symbol"] = df["symbol"].astype(str)
df["status"] = df["status"].astype(str)

# Проверяем наличие необходимых колонок, добавляем, если нет
if 'real_price' not in df.columns:
    df['real_price'] = None
if 'final_accuracy' not in df.columns:
    df['final_accuracy'] = None
if 'entry_window_minutes' not in df.columns:
    df['entry_window_minutes'] = None

# Основная панель
st.title("🧠 NeuroCoin AI: История прогнозов и точность")

# Фильтрация по монете и статусу
symbols = sorted(df["symbol"].unique())
status_options = df["status"].unique().tolist()
col1, col2 = st.columns(2)
symbol = col1.selectbox("Монета", symbols)
status = col2.selectbox("Статус прогноза", ["Все"] + status_options)

# Фильтрация
filtered = df[df["symbol"] == symbol]
if status != "Все":
    filtered = filtered[filtered["status"] == status]

st.write(f"**Всего сигналов:** {len(filtered)}")

# Определяем колонки для таблицы, только существующие
columns_to_show = ["id", "start_dt", "end_dt", "status", "predicted_price"]
if "real_price" in filtered.columns:
    columns_to_show.append("real_price")
if "final_accuracy" in filtered.columns:
    columns_to_show.append("final_accuracy")
if "entry_window_minutes" in filtered.columns:
    columns_to_show.append("entry_window_minutes")

st.dataframe(filtered.sort_values("start_dt", ascending=False)[columns_to_show])

# График: Предсказанная vs Реальная цена
if not filtered.empty and "real_price" in filtered.columns and "predicted_price" in filtered.columns:
    filtered_prices = filtered.dropna(subset=["real_price", "predicted_price"])
    if not filtered_prices.empty:
        st.subheader("📈 Предсказанная vs Реальная цена")
        st.line_chart(filtered_prices[["start_dt", "predicted_price", "real_price"]].set_index("start_dt"))

# График: Финальная точность по времени
if "final_accuracy" in filtered.columns and filtered["final_accuracy"].notnull().any():
    st.subheader("🎯 Точность прогнозов во времени")
    st.line_chart(filtered.set_index("start_dt")["final_accuracy"])

# График: Ошибка прогноза (MAE)
if "real_price" in filtered.columns and "predicted_price" in filtered.columns:
    filtered_err = filtered.dropna(subset=["real_price", "predicted_price"])
    if not filtered_err.empty:
        filtered_err = filtered_err.copy()
        filtered_err["abs_error"] = (filtered_err["real_price"] - filtered_err["predicted_price"]).abs()
        st.subheader("⚡ Абсолютная ошибка прогноза")
        st.line_chart(filtered_err.set_index("start_dt")["abs_error"])

st.markdown("---")
st.markdown("Made with ❤️ for NeuroCoin by [your team/AI]")

