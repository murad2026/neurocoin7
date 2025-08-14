"""
NeuroCoin Dashboard - User-Friendly Version
Понятный интерфейс для трейдеров
"""
import os
import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

# Конфигурация страницы
st.set_page_config(
    page_title="NeuroCoin | Trade Plans Dashboard", 
    layout="wide",
    page_icon="📈"
)

# Путь к БД
PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'signals.db')

def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@st.cache_data(ttl=60)
def load_data():
    if not os.path.exists(DB_PATH):
        return pd.DataFrame(), pd.DataFrame()
    
    conn = get_conn()
    signals = pd.read_sql_query("""
        SELECT * FROM signals 
        WHERE type = 'trade_plan' 
        ORDER BY created_at DESC
    """, conn)
    outcomes = pd.read_sql_query("SELECT * FROM outcomes", conn)
    conn.close()
    
    return signals, outcomes

def time_ago(timestamp):
    """Конвертирует timestamp в читаемое время"""
    try:
        dt = datetime.fromtimestamp(int(timestamp))
        now = datetime.now()
        diff = now - dt
        
        if diff.days > 0:
            return f"{diff.days} дн. назад"
        elif diff.seconds > 3600:
            hours = diff.seconds // 3600
            return f"{hours} ч. назад"
        elif diff.seconds > 60:
            minutes = diff.seconds // 60
            return f"{minutes} мин. назад"
        else:
            return "только что"
    except:
        return "неизвестно"

def format_price(price, symbol):
    """Форматирует цену в зависимости от символа"""
    try:
        price = float(price)
        if 'BTC' in symbol:
            return f"${price:,.0f}"
        elif 'ETH' in symbol or 'SOL' in symbol:
            return f"${price:,.2f}"
        else:
            return f"${price:.4f}"
    except:
        return str(price)

def get_risk_color(rr_value):
    """Возвращает цвет для индикатора риска"""
    try:
        rr = float(rr_value)
        if rr >= 2.0:
            return "🟢"  # Низкий риск
        elif rr >= 1.5:
            return "🟡"  # Средний риск
        else:
            return "🔴"  # Высокий риск
    except:
        return "⚪"

def main():
    # Заголовок с логотипом
    st.markdown("""
    <div style='text-align: center; margin-bottom: 2rem;'>
        <h1>📈 NeuroCoin Trade Plans</h1>
        <p style='font-size: 1.2rem; color: #666;'>Умные торговые планы для криптовалют</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Кнопка обновления
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("🔄 Обновить данные", use_container_width=True):
            load_data.clear()
            st.rerun()
    
    # Загружаем данные
    signals, outcomes = load_data()
    
    if signals.empty:
        st.info("📊 Данные загружаются... Торговые планы появятся в ближайшее время!")
        return
    
    # Объединяем с результатами
    df = signals.merge(outcomes, left_on="id", right_on="signal_id", how="left")
    
    # === ОСНОВНАЯ СТАТИСТИКА ===
    st.markdown("## 📊 Общая статистика")
    
    total_plans = len(df)
    evaluated_plans = (df["status"] == "evaluated").sum()
    successful_plans = (df["outcome"] == "TP1").sum()
    win_rate = (successful_plans / evaluated_plans * 100) if evaluated_plans > 0 else 0
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="📈 Всего планов",
            value=total_plans,
            help="Общее количество сгенерированных торговых планов"
        )
    
    with col2:
        st.metric(
            label="✅ Проверено",
            value=int(evaluated_plans),
            help="Планы, по которым уже известен результат"
        )
    
    with col3:
        st.metric(
            label="🎯 Успешность",
            value=f"{win_rate:.1f}%",
            help="Процент планов, достигших первой цели прибыли"
        )
    
    with col4:
        avg_r = df["r_achieved"].dropna().mean() if "r_achieved" in df.columns else 0
        st.metric(
            label="💰 Средняя прибыль",
            value=f"{avg_r:.2f}R" if avg_r > 0 else "0.00R",
            help="Средний мультипликатор прибыли (R = размер риска)"
        )
    
    # === АКТИВНЫЕ ПЛАНЫ ===
    st.markdown("## 🔥 Последние торговые планы")
    
    # Берем последние 10 планов
    recent_plans = df.head(10)
    
    if recent_plans.empty:
        st.info("Нет активных планов")
        return
    
    # Отображаем планы как карточки
    for idx, plan in recent_plans.iterrows():
        with st.container():
            st.markdown("---")
            
            # Заголовок плана
            col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
            
            with col1:
                direction_emoji = "🟢 LONG" if plan['direction'] == "Long" else "🔴 SHORT"
                st.markdown(f"### {direction_emoji} {plan['symbol']}")
                st.caption(f"⏰ {time_ago(plan['created_at'])}")
            
            with col2:
                risk_indicator = get_risk_color(plan.get('rr1', 0))
                st.markdown(f"**Риск/Прибыль**")
                st.markdown(f"{risk_indicator} 1:{plan.get('rr1', 0):.1f}")
            
            with col3:
                status = plan.get('status', 'pending')
                if status == 'pending':
                    st.markdown("**Статус**")
                    st.markdown("⏳ Ожидание")
                elif status == 'evaluated':
                    outcome = plan.get('outcome', 'unknown')
                    if outcome == 'TP1':
                        st.markdown("**Результат**")
                        st.markdown("✅ Прибыль")
                    elif outcome == 'SL':
                        st.markdown("**Результат**")
                        st.markdown("❌ Стоп-лосс")
                    else:
                        st.markdown("**Результат**")
                        st.markdown("⏸️ Истек")
            
            with col4:
                if plan.get('outcome') == 'TP1' and 'r_achieved' in plan:
                    r_value = plan.get('r_achieved', 0)
                    st.markdown("**Прибыль**")
                    st.markdown(f"💰 +{r_value:.2f}R")
            
            # Детали плана
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("**🎯 Точка входа**")
                entry_price = format_price(plan.get('entry_price', 0), plan['symbol'])
                st.markdown(f"`{entry_price}`")
                
                if 'entry_zone_low' in plan and 'entry_zone_high' in plan:
                    zone_low = format_price(plan['entry_zone_low'], plan['symbol'])
                    zone_high = format_price(plan['entry_zone_high'], plan['symbol'])
                    st.caption(f"Зона: {zone_low} - {zone_high}")
            
            with col2:
                st.markdown("**🛑 Стоп-лосс**")
                sl_price = format_price(plan.get('stop_loss', 0), plan['symbol'])
                st.markdown(f"`{sl_price}`")
                
                # Расчет процента риска
                try:
                    entry = float(plan.get('entry_price', 0))
                    sl = float(plan.get('stop_loss', 0))
                    if entry > 0:
                        risk_pct = abs((sl - entry) / entry * 100)
                        st.caption(f"Риск: -{risk_pct:.1f}%")
                except:
                    pass
            
            with col3:
                st.markdown("**💎 Цель прибыли**")
                tp_price = format_price(plan.get('take_profit_1', 0), plan['symbol'])
                st.markdown(f"`{tp_price}`")
                
                # Расчет процента прибыли
                try:
                    entry = float(plan.get('entry_price', 0))
                    tp = float(plan.get('take_profit_1', 0))
                    if entry > 0:
                        profit_pct = abs((tp - entry) / entry * 100)
                        st.caption(f"Прибыль: +{profit_pct:.1f}%")
                except:
                    pass
    
    # === ГРАФИК ПРОИЗВОДИТЕЛЬНОСТИ ===
    if not df.empty and 'r_achieved' in df.columns:
        st.markdown("## 📈 График производительности")
        
        # Фильтруем только завершенные планы
        completed = df.dropna(subset=['r_achieved']).copy()
        
        if not completed.empty:
            completed['date'] = pd.to_datetime(completed['created_at'], unit='s')
            completed = completed.sort_values('date')
            completed['cumulative_r'] = completed['r_achieved'].cumsum()
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=completed['date'],
                y=completed['cumulative_r'],
                mode='lines+markers',
                name='Накопительная прибыль (R)',
                line=dict(color='#00D4AA', width=3),
                marker=dict(size=8)
            ))
            
            fig.update_layout(
                title="Накопительная прибыль по времени",
                xaxis_title="Дата",
                yaxis_title="Прибыль (R)",
                height=400,
                showlegend=False
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    # === ПОЯСНЕНИЯ ===
    with st.expander("ℹ️ Пояснение терминов"):
        st.markdown("""
        **🎯 Точка входа** - Цена, по которой рекомендуется купить/продать криптовалюту
        
        **🛑 Стоп-лосс** - Цена, при достижении которой следует закрыть позицию для ограничения убытков
        
        **💎 Цель прибыли** - Цена, при достижении которой рекомендуется фиксировать прибыль
        
        **R (Risk)** - Единица измерения прибыли. 1R = размер вашего риска. Например, если вы рискуете $100 и получили 2R, то ваша прибыль $200.
        
        **🟢 LONG** - Покупка в ожидании роста цены
        
        **🔴 SHORT** - Продажа в ожидании падения цены
        """)

if __name__ == "__main__":
    main()
