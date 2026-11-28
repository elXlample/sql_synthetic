import streamlit as st
import pandas as pd
import base64
from sqlalchemy import create_engine
from tools import save_order_to_db # Импортируем функцию из твоего tools.py

# --- НАСТРОЙКА ПОДКЛЮЧЕНИЯ ---
engine = create_engine('postgresql://postgres:postgres@localhost:5432/retail')

st.set_page_config(page_title="Gifts B2B Store", page_icon="🎁", layout="wide")

@st.cache_data
def load_products():
    query = "SELECT * FROM mart.dim_product_categorized"
    return pd.read_sql(query, engine)

# Инициализируем "корзину" в сессии
if 'cart' not in st.session_state:
    st.session_state.cart = []

# --- ИНТЕРФЕЙС ---
# --- ФУНКЦИЯ ДЛЯ ЗАГРУЗКИ КАРТИНКИ ЛОКАЛЬНО ---
def get_base64_of_bin_file(bin_file):
    with open(bin_file, 'rb') as f:
        data = f.read()
    return base64.b64encode(data).decode()


# Читаем твою картинку (убедись, что header.jpg лежит в папке)
img_base64 = get_base64_of_bin_file('header.jpg')

# --- КРАСИВАЯ ШАПКА (БЕЗ ПУСТЫХ СТРОК И КОММЕНТАРИЕВ) ---
header_html = f"""
<div style="position: relative; width: 100%; height: 300px; border-radius: 15px; overflow: hidden; margin-bottom: 25px; background-image: url('data:image/jpeg;base64,{img_base64}'); background-size: contain; background-repeat: no-repeat; background-position: right center; background-color: #1E1E1E; box-shadow: 0 4px 15px rgba(0,0,0,0.2); display: flex; align-items: center;">
<div style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; background: linear-gradient(90deg, rgba(0,0,0,0.95) 0%, rgba(0,0,0,0.2) 100%);"></div>
<div style="position: relative; left: 50px; color: white; font-family: 'Helvetica Neue', sans-serif; max-width: 600px; z-index: 1;">
<h1 style="font-size: 48px; margin-bottom: 10px; font-weight: 700; letter-spacing: 1px; margin-top: 0;">Gifts B2B Store</h1>
<p style="font-size: 20px; opacity: 0.9; margin-top: 0;">Оптовые поставки подарков и сувениров для вашего бизнеса.</p>
</div>
</div>
"""

st.markdown(header_html, unsafe_allow_html=True)

df = load_products()

# --- САЙДБАР С ФИЛЬТРАМИ И КОРЗИНОЙ ---
with st.sidebar:
    st.header("Фильтры")
    # ВОТ ТОТ САМЫЙ ПРОПУЩЕННЫЙ КОД ФИЛЬТРОВ:
    categories = df['category'].dropna().unique()
    selected_categories = st.multiselect("Категории товаров:", categories, default=categories[:3])
    
    st.divider()
    
    st.header("🛒 Корзина")
    if len(st.session_state.cart) == 0:
        st.write("Пока пусто")
    else:
        total_sum = 0
        for item in st.session_state.cart:
            # Считаем сумму за этот конкретный товар (цена * количество)
            item_total = item['price'] * item['quantity']
            
            # Выводим красиво: "Название x 2 ($30.00)"
            st.write(f"- {item['name']} (x{item['quantity']}) — ${item_total:.2f}")
            total_sum += item_total
        
        st.divider()
        st.markdown(f"### Итого: ${total_sum:.2f}")
        
        if st.button("Оформить заказ (Запись в БД)"):
            try:
                save_order_to_db(st.session_state.cart, engine=engine) # Отправляем в базу (quantity там уже учтен)
                st.success("Заказ успешно записан в базу!")
                st.session_state.cart = [] 
                st.rerun() 
            except Exception as e:
                st.error(f"Ошибка записи в базу: {e}")
                
        if st.button("Очистить корзину 🗑️"):
            st.session_state.cart = []
            st.rerun()

# --- ОТОБРАЖЕНИЕ ТОВАРОВ ---
if not selected_categories:
    st.warning("Выберите хотя бы одну категорию в меню слева.")
else:
    filtered_df = df[df['category'].isin(selected_categories)]
    
    # Создаем сетку из 3 колонок
    cols = st.columns(3)
    
    for index, row in filtered_df.iterrows():
        col = cols[index % 3]
        
        with col:
            with st.container(border=True):
                st.markdown(f"### {row['description']}")
                st.caption(f"Код: {row['stockcode']} | Category: {row['category']}")
                st.markdown(f"**Price:** ${row['price']:.2f}")
                
                # Кнопка ДОБАВЛЕНИЯ в корзину
                if st.button("В корзину", key=f"add_{row['stockcode']}"):
                    found = False
                    # Ищем, есть ли уже этот товар в корзине
                    for item in st.session_state.cart:
                        if item['stockcode'] == row['stockcode']:
                            item['quantity'] += 1 # Если есть, просто плюсуем штуку
                            found = True
                            break
                    
                    # Если не нашли — добавляем как новый товар
                    if not found:
                        st.session_state.cart.append({
                            "stockcode": row['stockcode'],
                            "name": row['description'],
                            "price": row['price'],
                            "quantity": 1
                        })
                    
                    st.toast(f"{row['description']} Addded! (In cart: {next((i['quantity'] for i in st.session_state.cart if i['stockcode'] == row['stockcode']), 1)} colli.)")
                    st.rerun()