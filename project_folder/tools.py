from sqlalchemy import text
from datetime import datetime
import datetime
from datetime import timedelta
def read_sql_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as file:
        return file.read()





def save_order_to_db(cart_items,engine):
    # Генерируем уникальный номер заказа на основе текущего времени (например, SIM-20231122-1530)
    invoice_id = f"SIM-{datetime.now().strftime('%Y%m%d')}"
    invoicedate = '2011-09-30'
    
    # Твой ID клиента для тестов
    test_customer_id = 777 
    
    # Собираем все товары в один список для вставки
    insert_query = text("""
        INSERT INTO mart.pure_sales (invoice, stockcode, description, quantity, invoicedate, price, customer, is_cancelled, is_return)
        VALUES (:inv, :stock, :desc, :qty, :date, :price, :cust, :canc, :ret)
    """)
    
    # Открываем соединение с базой и вставляем данные
    with engine.begin() as conn:
        for item in cart_items:
            conn.execute(insert_query, {
                "inv": invoice_id,
                "stock": item['stockcode'],
                "desc": item['name'],
                "qty": item['quantity'],
                "date": invoicedate,
                "price": item['price'],
                "cust": test_customer_id,
                "canc": False,
                "ret": False
            })






def load_daily_data_to_mart(target_date, engine):
    # target_date должен быть в формате строки 'YYYY-MM-DD'
    
    # Сначала удаляем данные за этот день (если они там уже есть), 
    # чтобы не было дублей при повторном нажатии кнопки
    delete_query = text("DELETE FROM mart.pure_sales WHERE DATE(invoicedate) = :d")
    
    # Затем вставляем свежие данные из raw
    # ВНИМАНИЕ: Замени названия колонок на те, что у тебя в raw.online_retail_full!
    insert_query = text("""
        INSERT INTO mart.pure_sales (invoice, stockcode, description, quantity, invoicedate, price, customer, country)
        SELECT 
            invoice, stockcode, description, quantity, invoicedate, price, customer, country
        FROM raw.online_retail_full
        WHERE DATE(invoicedate) = :d AND is_cancelled = False AND is_return = False
          AND quantity > 0; -- Отсекаем возвраты/мусор прямо при загрузке
    """)
    
    # Открываем транзакцию и выполняем
    with engine.begin() as conn:
        conn.execute(delete_query, {"d": target_date})
        conn.execute(insert_query, {"d": target_date})