from tools import read_sql_file,load_daily_data_to_mart
import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
from datetime import timedelta
import datetime
# --- НАСТРОЙКА ПОДКЛЮЧЕНИЯ (Замени на свои данные) ---
# Пример для SQLite (файл базы лежит в папке с проектом):
# engine = create_engine('sqlite:///my_database.db')

engine = create_engine('postgresql://postgres:postgres@localhost:5432/retail')
# Инициализируем нашу "Текущую дату" в сессии

st.session_state.sim_date = datetime.date(2026,11,25)

# --- САЙДБАР С КНОПКОЙ "СЛЕДУЮЩИЙ ДЕНЬ" ---
with st.sidebar:
    st.header("⏳ Time management")
    st.write(f"Current date: **{st.session_state.sim_date.strftime('%Y-%m-%d')}**")
    
    if st.button("⏭️ Следующий день (+1)"):
        # 1. Вычисляем новую дату
        new_date = st.session_state.sim_date + timedelta(days=1)
        new_date_str = new_date.strftime('%Y-%m-%d')
        
        # 2. Загружаем данные за этот день в базу
        with st.spinner(f"Загрузка данных за {new_date_str}..."):
            try:
                load_daily_data_to_mart(new_date_str, engine)
                st.session_state.sim_date = new_date # Двигаем дату вперед
                st.rerun() # Перезагружаем дашборд
            except Exception as e:
                st.error(f"Ошибка загрузки: {e}")
# Пример для MySQL:
# engine = create_engine('mysql+pymysql://username:password@localhost:3306/mydatabase')
# ----------------------------------------------------

# 1. Заголовок
st.title("📊 Retail SQL Dashboard")
st.markdown("SQL data sales analysis.")
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "👑 Review", 
    "📈 Dynamic", 
    "📦 Goods", 
    "🌍 Clients", 
    "🚨 Risks"
])

current_date = st.session_state.sim_date.strftime('%Y-%m-%d')
# 1. Общая выручка за всё время (до текущей даты)
query_total = f"""
    SELECT 
        SUM(quantity * price) AS total_revenue,
        COUNT(DISTINCT invoice) AS total_orders
    FROM raw.online_retail_full
    WHERE invoicedate <= '{current_date}';
"""

# 2. Выручка по дням (для расчета d/d и w/w)
query_daily = f"""
    SELECT 
        DATE(invoicedate) AS sale_date,
        SUM(quantity * price) AS daily_revenue
    FROM raw.online_retail_full
    WHERE invoicedate <= '{current_date}'
    GROUP BY DATE(invoicedate)
    ORDER BY sale_date;
"""


    # 2. Функция для загрузки данных из БД
@st.cache_data # Это кэширует данные, чтобы дашборд не тормозил
def load_data(query):
    return pd.read_sql(query, engine)

# 3. Твои запросы (можешь взять из своих SQL-скриптов)
# Например, вытащим общую выручку и топ товаров
#query_revenue = "SELECT SUM(quantity*price) as total_quantity FROM stg.transactions;" # ЗАМЕНИ ИМЯ ТАБЛИЦЫ
#query_top_goods = "SELECT description, SUM(price) as total FROM stg.transactions GROUP BY description LIMIT 10;" # ЗАМЕНИ
#sql_query = read_sql_file('sql/07_top_goods.sql') 
query_categories = """
    SELECT 
        p.category,
        SUM(f.quantity * f.price) AS total_revenue_by_category
    FROM mart.pure_sales f
    LEFT JOIN mart.dim_product_categorized p ON f.stockcode = p.stockcode
    WHERE p.category IS NOT NULL AND invoicedate = (SELECT MAX(invoicedate) FROM mart.pure_sales)
    GROUP BY p.category
    ORDER BY total_revenue_by_category DESC;
"""

    # 4. Загружаем данные
with tab1:
    try:
        df_categories = load_data(query_categories)
        total = load_data(query_total)
        st.subheader("Revenue by category")
        st.bar_chart(df_categories.set_index('category')['total_revenue_by_category'])
        total_revenue = total['total_revenue'].iloc[0]
        report_date = total['report_date'].iloc[0]
        sales_count = total['sales_count'].iloc[0]
        avg_revenue = total_revenue / sales_count if sales_count > 0 else 0
        with st.columns:
            st.metric(label="", value=f"${total_revenue:,.2f}")
            
            st.caption(f"Data is provided from database for {report_date}")
        with st.container(border=True):
            st.subheader('Total revenue')
            st.metric(label="$", value=f"${total_revenue:,.2f}")
            st.caption(f"Data is provided from database for {report_date}")
        with st.container(border=True):
            st.subheader('Average revenue')
            st.metric(label="$", value=f"${total_revenue:,.2f}")
            st.caption(f"Data is provided from database for {report_date}")

        

        

    except Exception as e:
        st.error(f"Ошибка подключения или запроса: {e}")
        st.info("Проверь настройки подключения к базе данных и названия таблиц.")

with tab2:
    try:
        # Загружаем данные
        df_total = load_data(query_total)
        df_daily = load_data(query_daily)
        
        # --- СЧИТАЕМ БАЗОВЫЕ МЕТРИКИ ---
        total_rev = df_total['total_revenue'].iloc[0] if not df_total.empty else 0
        total_orders = df_total['total_orders'].iloc[0] if not df_total.empty else 0
        
        # --- СЧИТАЕМ D/D И W/W ---
        sim_date_str = st.session_state.sim_date.strftime('%Y-%m-%d')
        
        # Выручка за "сегодня"
        today_rev = df_daily[df_daily['sale_date'].astype(str) == sim_date_str]['daily_revenue'].sum()
        
        # Выручка за "вчера" (D-1)
        yesterday_date = (st.session_state.sim_date - timedelta(days=1)).strftime('%Y-%m-%d')
        yesterday_rev = df_daily[df_daily['sale_date'].astype(str) == yesterday_date]['daily_revenue'].sum()
        
        # Выручка за "ровно неделю назад" (D-7)
        last_week_date = (st.session_state.sim_date - timedelta(days=7)).strftime('%Y-%m-%d')
        last_week_rev = df_daily[df_daily['sale_date'].astype(str) == last_week_date]['daily_revenue'].sum()
        
        # Вычисляем дельту (разницу)
        dd_delta = today_rev - yesterday_rev
        ww_delta = today_rev - last_week_rev

        # --- ОТРИСОВКА ---
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(label="Total Revenue (All Time)", value=f"${total_rev:,.2f}")
        with col2:
            # Показываем выручку за прошлую неделю
            st.metric(label="Revenue Last Week", value=f"${last_week_rev:,.2f}")
        with col3:
            # Сегодняшняя выручка и разница с вчера
            st.metric(
                label="Revenue Today (D/D)", 
                value=f"${today_rev:,.2f}", 
                delta=f"{dd_delta:,.2f}"
            )
        with col4:
            # Сегодняшняя выручка и разница с прошлой неделей
            st.metric(
                label="Revenue Today (W/W)", 
                value=f"${today_rev:,.2f}", 
                delta=f"{ww_delta:,.2f}"
            )
    except Exception as e:
            st.error(f"Ошибка подключения или запроса: {e}")
            st.info("Проверь настройки подключения к базе данных и названия таблиц.")

with tab3:
    st.header("Общие показатели")


with tab4:
    st.header("Общие показатели")


with tab5:
    st.header("Общие показатели")




