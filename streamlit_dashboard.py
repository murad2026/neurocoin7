import streamlit as st
import pandas as pd
import json
from datetime import datetime

# Загрузка данных
with open('predictions_history.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
df = pd.DataFrame(data)

# Преобразуем даты к формату "дд.мм чч:мм"
def short_datetime(ts):
    try:
        ts = int(ts)
        if ts > 1e12:  # защита от миллисекунд
            ts = ts // 1000
        return datetime.fromtimestamp(ts).strftime('%d.%m %H:%M')
    except:
        return ""

df['Начало'] = df['timestamp_start'].apply(short_datetime)
if 'timestamp_end' in df.columns:
    df['Конец'] = df['timestamp_end'].apply(short_datetime)
else:
    df['Конец'] = ""

# Числовые поля — округляем и убираем пустые значения
df['Прогноз'] = df['predicted_price'].apply(lambda x: f"{x:,.2f}".replace(',', ' ') if pd.notnull(x) else "")
df['Факт'] = df['real_price'].apply(lambda x: f"{x:,.2f}".replace(',', ' ') if pd.notnull(x) and x not in ("", None) else "")
df['Точн., %'] = df['final_accuracy'].apply(lambda x: f"{x:.2f}" if pd.notnull(x) and x not in ("", None) else "")

# Опциональные поля для “Удержание”
def get_holding(col):
    if 'holding_times' in df.columns:
        return df['holding_times'].apply(lambda x: x.get(col, "") if isinstance(x, dict) else "")
    return [""] * len(df)

df['Уд. 90-100% (мин)'] = get_holding("90-100")
df['Уд. 70-90% (мин)'] = get_holding("70-90")
df['Вход, мин'] = df['entry_window_minutes'].apply(lambda x: int(x) if pd.notnull(x) else "")

# Итоговые столбцы для вывода
columns = [
    'Начало', 'Конец', 'symbol', 'Прогноз', 'Факт', 'Точн., %',
    'Вход, мин', 'Уд. 90-100% (мин)', 'Уд. 70-90% (мин)', 'status'
]
df_show = df[columns].rename(columns={'symbol': 'Символ', 'status': 'Статус'})

st.title("История прогнозов (NeuroCoin)")

# Сортировка по timestamp_start (точная, а не по строке даты)
if 'timestamp_start' in df.columns:
    df_show = df_show.loc[df.sort_values(by='timestamp_start', ascending=False).index]

st.dataframe(df_show, hide_index=True, use_container_width=True)

# График: прогноз vs реальная цена
if not df.empty:
    st.subheader("График: прогноз vs реальная цена")
    # Только те записи, где есть и прогноз, и факт
    df_graph = df[df['Факт'] != ""].sort_values('timestamp_end')
    if not df_graph.empty:
        st.line_chart(
            df_graph.set_index('Конец')[['predicted_price', 'real_price']].rename(
                columns={'predicted_price': 'Прогноз', 'real_price': 'Факт'}
            )
        )
    else:
        st.info("Недостаточно данных для построения графика.")
