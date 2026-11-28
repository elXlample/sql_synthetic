import streamlit as st
import pandas as pd
from sqlalchemy import create_engine

# Подключаемся к нашей новой базе
engine = create_engine('sqlite:///logistics.db')

st.title("🚚 Supply Chain & Logistics")
st.markdown("Управление складами, поставщиками и автозаказом.")

@st.cache_data
def load_data(query):
    return pd.read_sql(query, engine)

# --- МЕТРИКИ ---
df_inventory = load_data("SELECT * FROM fact_inventory")
df_po = load_data("SELECT * FROM fact_purchase_orders")

total_stock = df_inventory['quantity_on_hand'].sum()
out_of_stock = len(df_inventory[df_inventory['quantity_on_hand'] == 0])
active_pos = len(df_po[df_po['status'] == 'In Transit'])

c1, c2, c3 = st.columns(3)
c1.metric("Всего товаров на складах", f"{total_stock:,} шт.")
c2.metric("Позиции Out of Stock", f"{out_of_stock} шт.", delta_color="inverse")
c3.metric("Активных заказов (In Transit)", active_pos)

st.divider()

# --- ТАБЛИЦЫ ---
tab1, tab2, tab3 = st.tabs(["📦 Остатки на складах", "📋 Заказы поставщикам", "🏭 Поставщики"])

with tab1:
    st.subheader("Критические остатки (Требуется закупка)")
    # Показываем только то, что меньше safety_stock
    critical_stock = df_inventory[df_inventory['quantity_on_hand'] < df_inventory['safety_stock']]
    st.dataframe(critical_stock.sort_values('quantity_on_hand'), use_container_width=True)

with tab2:
    st.subheader("Активные заказы (В пути)")
    st.dataframe(df_po[df_po['status'] == 'In Transit'], use_container_width=True)

with tab3:
    st.subheader("Справочник поставщиков")
    df_suppliers = load_data("SELECT * FROM dim_suppliers")
    st.dataframe(df_suppliers, use_container_width=True)

# Кнопка для запуска автозаказа
if st.sidebar.button("🧠 Запустить Автозаказ"):
    # В реальном проекте здесь был бы вызов логики из auto_reorder.py
    st.sidebar.success("Логика автозаказа запущена! (В разработке)")