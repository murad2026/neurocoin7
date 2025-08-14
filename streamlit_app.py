import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os
import time

# Конфигурация страницы
st.set_page_config(
    page_title="NeuroCoin MVP Dashboard",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Путь к базе данных
# Унифицированный путь к БД для всех сервисов  
PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'signals.db')

@st.cache_data(ttl=300)  # Кэш на 5 минут
def load_signals_data():
    """Загружает данные торговых планов и их результаты"""
    if not os.path.exists(DB_PATH):
        return pd.DataFrame(), pd.DataFrame()
    
    try:
        conn = sqlite3.connect(DB_PATH)
        
        # Торговые планы
        signals_query = """
        SELECT s.*, o.outcome, o.r_achieved, o.outcome_time
        FROM signals s
        LEFT JOIN outcomes o ON s.id = o.signal_id
        WHERE s.type = 'trade_plan'
        ORDER BY s.created_at DESC
        """
        signals_df = pd.read_sql_query(signals_query, conn)
        
        # Статистика по дням
        daily_stats_query = """
        SELECT 
            DATE(created_at, 'unixepoch') as date,
            COUNT(*) as total_plans,
            SUM(CASE WHEN o.outcome = 'TP1' THEN 1 ELSE 0 END) as wins,
            SUM(CASE WHEN o.outcome = 'SL' THEN 1 ELSE 0 END) as losses,
            SUM(CASE WHEN o.outcome = 'expired' THEN 1 ELSE 0 END) as expired,
            AVG(CASE WHEN o.r_achieved IS NOT NULL THEN o.r_achieved ELSE 0 END) as avg_r
        FROM signals s
        LEFT JOIN outcomes o ON s.id = o.signal_id
        WHERE s.type = 'trade_plan'
        GROUP BY DATE(created_at, 'unixepoch')
        ORDER BY date DESC
        """
        daily_df = pd.read_sql_query(daily_stats_query, conn)
        
        conn.close()
        return signals_df, daily_df
        
    except Exception as e:
        st.error(f"Ошибка загрузки данных: {e}")
        return pd.DataFrame(), pd.DataFrame()

def format_timestamp(ts):
    """Форматирует timestamp в читаемый вид"""
    if pd.isna(ts):
        return "N/A"
    return datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d %H:%M")

def calculate_kpis(signals_df):
    """Вычисляет ключевые показатели"""
    if signals_df.empty:
        return {
            'total_plans': 0,
            'evaluated': 0,
            'pending': 0,
            'win_rate': 0,
            'avg_r': 0,
            'total_r': 0,
            'max_drawdown': 0,
            'best_plan': 0,
            'worst_plan': 0
        }
    
    total_plans = len(signals_df)
    evaluated = len(signals_df[signals_df['outcome'].notna()])
    pending = len(signals_df[signals_df['outcome'].isna()])
    
    # Только оцененные планы
    evaluated_df = signals_df[signals_df['outcome'].notna()]
    
    if evaluated > 0:
        wins = len(evaluated_df[evaluated_df['outcome'] == 'TP1'])
        win_rate = (wins / evaluated) * 100
        
        r_values = evaluated_df['r_achieved'].fillna(0)
        avg_r = r_values.mean()
        total_r = r_values.sum()
        
        # Максимальная просадка (кумулятивная)
        cumulative_r = r_values.cumsum()
        running_max = cumulative_r.expanding().max()
        drawdown = running_max - cumulative_r
        max_drawdown = drawdown.max()
        
        best_plan = r_values.max()
        worst_plan = r_values.min()
    else:
        win_rate = avg_r = total_r = max_drawdown = best_plan = worst_plan = 0
    
    return {
        'total_plans': total_plans,
        'evaluated': evaluated,
        'pending': pending,
        'win_rate': win_rate,
        'avg_r': avg_r,
        'total_r': total_r,
        'max_drawdown': max_drawdown,
        'best_plan': best_plan,
        'worst_plan': worst_plan
    }

def main():
    # Заголовок
    st.title("🚀 NeuroCoin MVP Dashboard")
    st.markdown("**Real-time Trade Plan Performance & Analytics**")
    
    # Боковая панель
    with st.sidebar:
        st.header("⚙️ Controls")
        
        # Кнопка обновления
        if st.button("🔄 Refresh Data", type="primary"):
            st.cache_data.clear()
            st.rerun()
        
        # Информация о системе
        st.header("📊 System Info")
        st.info(f"**Database:** {DB_PATH}")
        st.info(f"**Last Update:** {datetime.now().strftime('%H:%M:%S')}")
        
        # Фильтры
        st.header("🔍 Filters")
        show_pending = st.checkbox("Show Pending Plans", value=True)
        show_expired = st.checkbox("Show Expired Plans", value=True)
    
    # Загрузка данных
    with st.spinner("Loading data..."):
        signals_df, daily_df = load_signals_data()
    
    if signals_df.empty:
        st.warning("📭 No trade plans found. Generate some plans to populate the dashboard!")
        st.code("curl 'https://neurocoin-api.onrender.com/trade_plan/BTCUSDT?balance=2000&risk=1.5'")
        return
    
    # Применение фильтров
    filtered_df = signals_df.copy()
    if not show_pending:
        filtered_df = filtered_df[filtered_df['outcome'].notna()]
    if not show_expired:
        filtered_df = filtered_df[filtered_df['outcome'] != 'expired']
    
    # KPI метрики
    kpis = calculate_kpis(signals_df)
    
    # Отображение KPI
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric(
            label="📊 Total Plans",
            value=kpis['total_plans'],
            delta=f"{kpis['pending']} pending"
        )
    
    with col2:
        st.metric(
            label="🎯 Win Rate",
            value=f"{kpis['win_rate']:.1f}%",
            delta=f"{kpis['evaluated']} evaluated"
        )
    
    with col3:
        st.metric(
            label="📈 Avg R-Multiple",
            value=f"{kpis['avg_r']:.2f}",
            delta=f"Total: {kpis['total_r']:.2f}R"
        )
    
    with col4:
        st.metric(
            label="📉 Max Drawdown",
            value=f"{kpis['max_drawdown']:.2f}R",
            delta="Lower is better",
            delta_color="inverse"
        )
    
    with col5:
        st.metric(
            label="🏆 Best/Worst",
            value=f"{kpis['best_plan']:.2f}R",
            delta=f"{kpis['worst_plan']:.2f}R"
        )
    
    # Графики
    if not daily_df.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📊 Daily Performance")
            daily_df['win_rate'] = (daily_df['wins'] / daily_df['total_plans'] * 100).fillna(0)
            
            fig = px.line(
                daily_df.head(30), 
                x='date', 
                y='win_rate',
                title="Win Rate Over Time",
                labels={'win_rate': 'Win Rate (%)', 'date': 'Date'}
            )
            fig.update_traces(line_color='#00ff88')
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("💰 Cumulative R-Multiple")
            if 'r_achieved' in signals_df.columns:
                r_data = signals_df[signals_df['r_achieved'].notna()].copy()
                if not r_data.empty:
                    r_data = r_data.sort_values('created_at')
                    r_data['cumulative_r'] = r_data['r_achieved'].cumsum()
                    r_data['date'] = pd.to_datetime(r_data['created_at'], unit='s')
                    
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=r_data['date'],
                        y=r_data['cumulative_r'],
                        mode='lines+markers',
                        name='Cumulative R',
                        line=dict(color='#ff6b6b')
                    ))
                    fig.update_layout(
                        title="Cumulative R-Multiple",
                        xaxis_title="Date",
                        yaxis_title="Cumulative R"
                    )
                    st.plotly_chart(fig, use_container_width=True)
    
    # Таблица торговых планов
    st.subheader("📋 Trade Plans History")
    
    if not filtered_df.empty:
        # Подготовка данных для отображения
        display_df = filtered_df.copy()
        display_df['Created'] = display_df['created_at'].apply(format_timestamp)
        display_df['Symbol'] = display_df['symbol']
        display_df['Direction'] = display_df['direction']
        display_df['Entry'] = display_df['entry_price'].round(2)
        display_df['SL'] = display_df['stop_loss'].round(4)
        display_df['TP1'] = display_df['take_profit_1'].round(4)
        display_df['RR1'] = display_df['rr1'].round(2)
        display_df['Risk $'] = display_df['risk_amount'].round(2)
        display_df['Outcome'] = display_df['outcome'].fillna('Pending')
        display_df['R Achieved'] = display_df['r_achieved'].round(3)
        
        # Цветовая схема для статусов
        def style_outcome(val):
            if val == 'TP1':
                return 'background-color: #d4edda; color: #155724'
            elif val == 'SL':
                return 'background-color: #f8d7da; color: #721c24'
            elif val == 'expired':
                return 'background-color: #fff3cd; color: #856404'
            else:
                return 'background-color: #e2e3e5; color: #383d41'
        
        styled_df = display_df[['Created', 'Symbol', 'Direction', 'Entry', 'SL', 'TP1', 'RR1', 'Risk $', 'Outcome', 'R Achieved']].style.applymap(
            style_outcome, subset=['Outcome']
        )
        
        st.dataframe(styled_df, use_container_width=True, height=400)
        
        # Статистика по символам
        st.subheader("📈 Performance by Symbol")
        symbol_stats = filtered_df.groupby('symbol').agg({
            'id': 'count',
            'outcome': lambda x: (x == 'TP1').sum(),
            'r_achieved': 'mean'
        }).round(2)
        symbol_stats.columns = ['Total Plans', 'Wins', 'Avg R']
        symbol_stats['Win Rate %'] = ((symbol_stats['Wins'] / symbol_stats['Total Plans']) * 100).round(1)
        
        st.dataframe(symbol_stats, use_container_width=True)
    
    else:
        st.info("No plans match the current filters.")
    
    # Footer
    st.markdown("---")
    st.markdown("🤖 **NeuroCoin MVP** | Automated Trade Plan Generation & Performance Tracking")

if __name__ == "__main__":
    main()
