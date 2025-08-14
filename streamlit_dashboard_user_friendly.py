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

# Конфигурация страницы с мобильной адаптацией
st.set_page_config(
    page_title="NeuroCoin | Trade Plans Dashboard", 
    layout="wide",
    page_icon="📈",
    initial_sidebar_state="collapsed"  # Скрываем sidebar на мобильных
)

# Путь к БД
PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'signals.db')

def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def load_data(show_fresh_plans=False):
    """
    Загружает данные с ограничениями для гостей
    show_fresh_plans: True для авторизованных пользователей
    """
    # Простой кэш с учетом параметра
    cache_key = f"data_{show_fresh_plans}"
    cache_time_key = f"data_time_{show_fresh_plans}"
    
    if cache_key in st.session_state and cache_time_key in st.session_state:
        # Проверяем не устарел ли кэш (60 секунд)
        if (datetime.now() - st.session_state[cache_time_key]).total_seconds() < 60:
            return st.session_state[cache_key]
    
    if not os.path.exists(DB_PATH):
        empty_data = (pd.DataFrame(), pd.DataFrame())
        st.session_state[cache_key] = empty_data
        st.session_state[cache_time_key] = datetime.now()
        return empty_data
    
    conn = get_conn()
    
    # Для гостей показываем только планы старше 2 часов (так как генерация каждый час)
    if not show_fresh_plans:
        hours_ago = int((datetime.now() - timedelta(hours=2)).timestamp())
        signals = pd.read_sql_query("""
            SELECT * FROM signals 
            WHERE type = 'trade_plan' AND created_at < ?
            ORDER BY created_at DESC
        """, conn, params=(hours_ago,))
    else:
        # Для авторизованных - все планы
        signals = pd.read_sql_query("""
            SELECT * FROM signals 
            WHERE type = 'trade_plan' 
            ORDER BY created_at DESC
        """, conn)
    
    outcomes = pd.read_sql_query("SELECT * FROM outcomes", conn)
    conn.close()
    
    # Сохраняем в кэш
    result = (signals, outcomes)
    st.session_state[cache_key] = result
    st.session_state[cache_time_key] = datetime.now()
    
    return result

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

def check_access():
    """Проверяет права доступа к свежим планам"""
    # Проверяем URL параметры (используем совместимый метод)
    try:
        # Попробуем новый способ (Streamlit 1.28+)
        query_params = st.query_params
        access_key = query_params.get("key", "")
    except AttributeError:
        # Fallback для старых версий Streamlit
        query_params = st.experimental_get_query_params()
        access_key = query_params.get("key", [""])[0]
    
    # Простой access key для авторизованных пользователей
    if access_key == "neurocoin_pro_2024":
        return True
    
    # Проверяем сохраненный ключ в session state
    if 'authenticated' in st.session_state and st.session_state.authenticated:
        return True
    
    return False

def show_access_form():
    """Показывает форму для получения доступа к свежим планам"""
    st.warning("🔒 **Гостевой режим** - показаны только планы старше 2 часов")
    
    with st.expander("🔑 Получить доступ к свежим планам"):
        st.info("""
        **Для доступа к актуальным планам:**
        1. 📝 [Зарегистрируйтесь на сайте](https://neurocoin-webapp.onrender.com/register)
        2. 💳 Оформите подписку Pro
        3. 🔗 Используйте персональную ссылку из аккаунта
        """)
        
        # Простая форма для ввода access key
        access_key = st.text_input("Или введите ключ доступа:", type="password")
        if st.button("Войти"):
            if access_key == "neurocoin_pro_2024":
                st.session_state.authenticated = True
                st.success("✅ Доступ получен! Обновляем данные...")
                # Совместимый способ перезапуска
                try:
                    st.rerun()
                except AttributeError:
                    st.experimental_rerun()
            else:
                st.error("❌ Неверный ключ доступа")

def main():
    # Проверяем права доступа
    has_access = check_access()
    
    # CSS для единого спокойного дизайна (как на главном сайте)
    st.markdown("""
    <style>
        /* Основная цветовая схема - спокойная сине-серая (как на главном сайте) */
        :root {
            --primary-color: #667eea;
            --primary-dark: #5a67d8;
            --secondary-color: #64748b;
            --success-color: #10b981;
            --danger-color: #ef4444;
            --background-light: #f8fafc;
            --text-dark: #1e293b;
            --text-muted: #64748b;
            --border-color: #e2e8f0;
            --white: #ffffff;
        }
        
        /* Убираем яркие цвета Streamlit по умолчанию */
        .stApp {
            background-color: var(--background-light);
        }
        
        /* Мобильная адаптация */
        @media (max-width: 768px) {
            .main .block-container {
                padding: 1rem 0.5rem;
            }
            h1 { font-size: 1.5rem !important; }
            h2 { font-size: 1.2rem !important; }
            h3 { font-size: 1rem !important; }
        }
        
        /* Спокойные кнопки (без градиентов) */
        .stButton button {
            background: var(--primary-color) !important;
            border: none !important;
            border-radius: 8px !important;
            color: white !important;
            font-weight: 500 !important;
            min-height: 44px !important;
            transition: all 0.2s ease !important;
            box-shadow: none !important;
        }
        
        .stButton button:hover {
            background: var(--primary-dark) !important;
            transform: none !important;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1) !important;
        }
        
        /* Классические карточки */
        .stMetric {
            background: var(--white) !important;
            border: 1px solid var(--border-color) !important;
            border-radius: 8px !important;
            padding: 1rem !important;
            box-shadow: 0 1px 3px rgba(0,0,0,0.05) !important;
        }
        
        /* Спокойные цветовые индикаторы */
        .long-indicator { 
            color: var(--success-color) !important; 
            font-weight: 600 !important; 
        }
        
        .short-indicator { 
            color: var(--danger-color) !important; 
            font-weight: 600 !important; 
        }
        
        /* Классические теги */
        .price-tag { 
            background: var(--background-light) !important;
            border: 1px solid var(--border-color) !important;
            color: var(--text-dark) !important;
            padding: 0.25rem 0.75rem !important;
            border-radius: 6px !important;
            font-family: 'SF Mono', 'Monaco', monospace !important;
            font-weight: 500 !important;
            font-size: 0.875rem !important;
        }
        
        /* Единообразные заголовки */
        h1, h2, h3, h4, h5, h6 {
            color: var(--text-dark) !important;
            font-weight: 600 !important;
        }
        
        /* Приглушенный текст */
        .stMarkdown p {
            color: var(--text-muted) !important;
        }
        
        /* Спокойные алерты */
        .stAlert {
            border-radius: 8px !important;
            border: 1px solid var(--border-color) !important;
        }
        
        /* Убираем яркие акценты */
        .stPlotlyChart {
            background: var(--white) !important;
            border-radius: 8px !important;
            border: 1px solid var(--border-color) !important;
        }
    </style>
    """, unsafe_allow_html=True)
    
    # Заголовок с мобильной адаптацией и индикатором режима
    access_badge = "🔓 Pro Access" if has_access else "🔒 Guest Mode"
    badge_color = "#10b981" if has_access else "#64748b"  # Спокойные цвета
    
    st.markdown(f"""
    <div style='text-align: center; margin-bottom: 1.5rem;'>
        <h1>📈 NeuroCoin Trade Plans 
        <span style='background: {badge_color}; color: white; padding: 4px 12px; border-radius: 15px; font-size: 14px; margin-left: 15px;'>
            {access_badge}
        </span></h1>
        <p style='font-size: 1rem; color: #666; margin: 0;'>Умные торговые планы для криптовалют</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Кнопка обновления
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("🔄 Обновить данные", use_container_width=True):
            # Очищаем кэш для обоих режимов
            for key in list(st.session_state.keys()):
                if key.startswith('data_') or key.startswith('data_time_'):
                    del st.session_state[key]
            
            # Совместимый способ перезапуска
            try:
                st.rerun()
            except AttributeError:
                st.experimental_rerun()
    
    # Показываем форму доступа если нужно
    if not has_access:
        show_access_form()
    
    # Загружаем данные с учетом прав доступа
    signals, outcomes = load_data(show_fresh_plans=has_access)
    
    if signals.empty:
        if has_access:
            st.info("📊 Данные загружаются... Торговые планы появятся в ближайшее время!")
        else:
            st.info("📊 Нет устаревших планов для показа. Свежие планы доступны только Pro пользователям!")
        return
    
    # Показываем информацию о скрытых планах для гостей
    if not has_access:
        # Подсчитываем скрытые планы (свежие, младше 2 часов)
        conn = get_conn()
        hours_ago = int((datetime.now() - timedelta(hours=2)).timestamp())
        hidden_count = conn.execute("""
            SELECT COUNT(*) FROM signals 
            WHERE type = 'trade_plan' AND created_at >= ?
        """, (hours_ago,)).fetchone()[0]
        conn.close()
        
        if hidden_count > 0:
            st.info(f"🔒 **{hidden_count} свежих планов скрыто** - доступны только Pro пользователям")
    
    # Объединяем с результатами
    df = signals.merge(outcomes, left_on="id", right_on="signal_id", how="left")
    
    # === ОСНОВНАЯ СТАТИСТИКА ===
    st.markdown("## 📊 Общая статистика")
    
    total_plans = len(df)
    evaluated_plans = (df["status"] == "evaluated").sum()
    successful_plans = (df["outcome"] == "TP1").sum()
    win_rate = (successful_plans / evaluated_plans * 100) if evaluated_plans > 0 else 0
    
    # Мобильная адаптация: 2x2 на мобильных, 4x1 на десктопе
    col1, col2 = st.columns(2)
    col3, col4 = st.columns(2)
    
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
    
    # Отображаем планы как карточки (мобильная адаптация)
    for idx, plan in recent_plans.iterrows():
        direction_class = "long-indicator" if plan['direction'] == "Long" else "short-indicator"
        direction_emoji = "📈 LONG" if plan['direction'] == "Long" else "📉 SHORT"  # Спокойные иконки
        
        with st.container():
            st.markdown("---")
            
            # Заголовок плана (мобильная версия)
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f'<h3 class="{direction_class}">{direction_emoji} {plan["symbol"]}</h3>', unsafe_allow_html=True)
            with col2:
                st.caption(f"⏰ {time_ago(plan['created_at'])}")
            
            # Статус и риск (одна строка)
            col1, col2, col3 = st.columns(3)
            with col1:
                risk_indicator = get_risk_color(plan.get('rr1', 0))
                st.markdown(f"**Риск/Прибыль:** {risk_indicator} 1:{plan.get('rr1', 0):.1f}")
            
            with col2:
                status = plan.get('status', 'pending')
                if status == 'pending':
                    st.markdown("**Статус:** ⏳ Ожидание")
                elif status == 'evaluated':
                    outcome = plan.get('outcome', 'unknown')
                    if outcome == 'TP1':
                        st.markdown("**Результат:** ✅ Прибыль")
                    elif outcome == 'SL':
                        st.markdown("**Результат:** ❌ Стоп-лосс")
                    else:
                        st.markdown("**Результат:** ⏸️ Истек")
            
            with col3:
                if plan.get('outcome') == 'TP1' and 'r_achieved' in plan:
                    r_value = plan.get('r_achieved', 0)
                    st.markdown(f"**Прибыль:** 💰 +{r_value:.2f}R")
            
            # Цены (мобильная адаптация)
            st.markdown("**💰 Торговые уровни:**")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                entry_price = format_price(plan.get('entry_price', 0), plan['symbol'])
                st.markdown(f'🎯 **Вход:** <span class="price-tag">{entry_price}</span>', unsafe_allow_html=True)
            
            with col2:
                sl_price = format_price(plan.get('stop_loss', 0), plan['symbol'])
                st.markdown(f'🛑 **Стоп:** <span class="price-tag">{sl_price}</span>', unsafe_allow_html=True)
            
            with col3:
                tp_price = format_price(plan.get('take_profit_1', 0), plan['symbol'])
                st.markdown(f'💎 **Цель:** <span class="price-tag">{tp_price}</span>', unsafe_allow_html=True)
            
            # Проценты изменения
            try:
                entry = float(plan.get('entry_price', 0))
                sl = float(plan.get('stop_loss', 0))
                tp = float(plan.get('take_profit_1', 0))
                
                if entry > 0:
                    risk_pct = abs((sl - entry) / entry * 100)
                    profit_pct = abs((tp - entry) / entry * 100)
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.caption(f"📉 Риск: -{risk_pct:.1f}%")
                    with col2:
                        st.caption(f"📈 Потенциал: +{profit_pct:.1f}%")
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
                line=dict(color='#667eea', width=3),  # Спокойный синий
                marker=dict(size=8)
            ))
            
            fig.update_layout(
                title="Накопительная прибыль по времени",
                xaxis_title="Дата",
                yaxis_title="Прибыль (R)",
                height=300,  # Меньше высота для мобильных
                showlegend=False,
                margin=dict(l=20, r=20, t=40, b=20),  # Компактные отступы
                font=dict(size=12)  # Читаемый шрифт на мобильных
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
