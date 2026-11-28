import pandas as pd
import random
import datetime
from sqlalchemy import create_engine, text

# Подключение к базе (замени на свои данные, если они отличаются)
engine = create_engine('postgresql://postgres:postgres@localhost:5432/retail')
df_country = pd.read_sql("SELECT DISTINCT country FROM mart.dim_customer",engine)
countries_list = df_country['country'].tolist()
def generate_daily_sales(sim_date):
    """Генерирует продажи за конкретный день"""
    
    # 1. Достаем список товаров из базы
    df_products = pd.read_sql("SELECT stockcode, description, price FROM mart.dim_product_categorized", engine)
    if df_products.empty:
        print("Нет товаров в базе для генерации!")
        return

    # 2. Определяем, сколько заказов было за день (например, от 10 до 50 чеков)
    num_invoices = random.randint(10, 100)
    
    sales_data = []
    
    # 3. Генерируем чеки
    for i in range(num_invoices):
        invoice_id = f"SIM-{sim_date.strftime('%Y%m%d')}-{i}"
        customer_id = random.randint(10000, 15000)
        country = random.choice(countries_list)
        
        # В одном чеке от 1 до 5 разных товаров
        num_items = random.randint(1, 50)
        items = df_products.sample(n=num_items)
        
        for _, item in items.iterrows():
            # Количество от 1 до 10 (оптовик!)
            qty = random.randint(1, 100)
            price = item['price']
            
            sales_data.append({
                'invoice': invoice_id,
                'stockcode': item['stockcode'],
                'description': item['description'],
                'quantity': qty,
                'invoicedate': sim_date,
                'price': price,
                'customer': customer_id,
                'country': country
            })

    # 4. Записываем сгенерированные данные в базу
    if sales_data:
        df_to_insert = pd.DataFrame(sales_data)
        # Записываем в raw или сразу в mart. Лучше в stg/raw, чтобы потом прогнать через SQL-скрипты
        df_to_insert.to_sql('online_retail_full', engine, schema='raw', if_exists='append', index=False)
        print(f"Сгенерировано {len(sales_data)} строк продаж за {sim_date.date()}")

# Тест: генерируем данные на сегодня
if __name__ == "__main__":
    today = datetime.datetime.now()
    generate_daily_sales(today)