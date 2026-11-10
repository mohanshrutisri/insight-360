"""
Insight 360 - Benchmark Olist Dataset Generator
Generates realistic, statistically representative Brazilian E-Commerce data
conforming strictly to the 9 Olist CSV schemas for zero-friction demonstration.
"""

from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime, timedelta
import random
import uuid
import pandas as pd
import numpy as np
from config.settings import settings


# Brazilian cities & states distribution
BRAZILIAN_LOCATIONS = [
    ("sao paulo", "SP", "01000"),
    ("campinas", "SP", "13000"),
    ("rio de janeiro", "RJ", "20000"),
    ("niteroi", "RJ", "24000"),
    ("belo horizonte", "MG", "30000"),
    ("uberlandia", "MG", "38400"),
    ("curitiba", "PR", "80000"),
    ("porto alegre", "RS", "90000"),
    ("salvador", "BA", "40000"),
    ("brasilia", "DF", "70000"),
    ("recife", "PE", "50000"),
    ("fortaleza", "CE", "60000"),
]

# Product categories with English translations
PRODUCT_CATEGORIES = [
    ("beleza_saude", "health_beauty", 85.0),
    ("relogios_presentes", "watches_gifts", 195.0),
    ("cama_mesa_banho", "bed_bath_table", 110.0),
    ("esporte_lazer", "sports_leisure", 130.0),
    ("informatica_acessorios", "computers_accessories", 160.0),
    ("moveis_decoracao", "furniture_decor", 145.0),
    ("utilidades_domesticas", "housewares", 90.0),
    ("telefonia", "telephony", 105.0),
    ("automotivo", "auto", 140.0),
    ("brinquedos", "toys", 115.0),
    ("eletronicos", "electronics", 175.0),
    ("perfumaria", "perfumery", 125.0),
]

PAYMENT_TYPES = ["credit_card", "boleto", "voucher", "debit_card"]
PAYMENT_WEIGHTS = [0.74, 0.19, 0.04, 0.03]


def generate_olist_benchmark(
    num_customers: int = 1200,
    num_orders: int = 1800,
    output_dir: Path = settings.DATA_RAW_DIR,
    seed: int = 42
) -> Dict[str, pd.DataFrame]:
    """Generate statistically consistent benchmark Olist datasets."""
    random.seed(seed)
    np.random.seed(seed)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Product Category Translations
    cat_df = pd.DataFrame([
        {"product_category_name": p, "product_category_name_english": e}
        for p, e, _ in PRODUCT_CATEGORIES
    ])
    cat_df.to_csv(output_dir / "product_category_name_translation.csv", index=False)

    # 2. Products
    num_products = 250
    products_data = []
    product_ids = [f"prod_{uuid.uuid4().hex[:16]}" for _ in range(num_products)]
    for pid in product_ids:
        cat_p, cat_e, base_price = random.choice(PRODUCT_CATEGORIES)
        products_data.append({
            "product_id": pid,
            "product_category_name": cat_p,
            "product_name_lenght": random.randint(25, 60),
            "product_description_lenght": random.randint(150, 1200),
            "product_photos_qty": random.randint(1, 6),
            "product_weight_g": random.randint(200, 8000),
            "product_length_cm": random.randint(15, 60),
            "product_height_cm": random.randint(10, 45),
            "product_width_cm": random.randint(10, 50),
        })
    products_df = pd.DataFrame(products_data)
    products_df.to_csv(output_dir / "olist_products_dataset.csv", index=False)

    # 3. Sellers
    num_sellers = 60
    sellers_data = []
    seller_ids = [f"seller_{uuid.uuid4().hex[:16]}" for _ in range(num_sellers)]
    for sid in seller_ids:
        city, state, zip_prefix = random.choice(BRAZILIAN_LOCATIONS)
        sellers_data.append({
            "seller_id": sid,
            "seller_zip_code_prefix": zip_prefix,
            "seller_city": city,
            "seller_state": state,
        })
    sellers_df = pd.DataFrame(sellers_data)
    sellers_df.to_csv(output_dir / "olist_sellers_dataset.csv", index=False)

    # 4. Customers
    customers_data = []
    customer_ids = []
    unique_customer_ids = [f"uniq_{uuid.uuid4().hex[:16]}" for _ in range(int(num_customers * 0.85))]
    for i in range(num_customers):
        cid = f"cust_{uuid.uuid4().hex[:16]}"
        customer_ids.append(cid)
        uid = random.choice(unique_customer_ids)
        city, state, zip_prefix = random.choice(BRAZILIAN_LOCATIONS)
        customers_data.append({
            "customer_id": cid,
            "customer_unique_id": uid,
            "customer_zip_code_prefix": zip_prefix,
            "customer_city": city,
            "customer_state": state,
        })
    customers_df = pd.DataFrame(customers_data)
    customers_df.to_csv(output_dir / "olist_customers_dataset.csv", index=False)

    # 5. Orders, Order Items, Payments, Reviews
    base_date = datetime(2023, 1, 1)
    orders_data = []
    items_data = []
    payments_data = []
    reviews_data = []

    for i in range(num_orders):
        order_id = f"ord_{uuid.uuid4().hex[:16]}"
        cust_id = random.choice(customer_ids)

        # Timeline spread over 18 months
        days_offset = random.randint(0, 540)
        purchase_time = base_date + timedelta(days=days_offset, hours=random.randint(8, 22), minutes=random.randint(0, 59))
        approval_time = purchase_time + timedelta(minutes=random.randint(15, 360))

        # Delivery logic (some late deliveries for delivery intelligence & anomaly detection)
        is_late = random.random() < 0.08  # 8% late orders
        carrier_days = random.randint(1, 4)
        carrier_time = approval_time + timedelta(days=carrier_days)

        delivery_days = random.randint(4, 18) if not is_late else random.randint(22, 45)
        delivered_time = carrier_time + timedelta(days=delivery_days)
        estimated_delivery = purchase_time + timedelta(days=random.randint(14, 25))

        order_status = "delivered"
        if i % 40 == 0:
            order_status = "shipped"
            delivered_time = None
        elif i % 80 == 0:
            order_status = "canceled"
            delivered_time = None
            carrier_time = None

        orders_data.append({
            "order_id": order_id,
            "customer_id": cust_id,
            "order_status": order_status,
            "order_purchase_timestamp": purchase_time.strftime("%Y-%m-%d %H:%M:%S"),
            "order_approved_at": approval_time.strftime("%Y-%m-%d %H:%M:%S") if order_status != "canceled" else None,
            "order_delivered_carrier_date": carrier_time.strftime("%Y-%m-%d %H:%M:%S") if carrier_time else None,
            "order_delivered_customer_date": delivered_time.strftime("%Y-%m-%d %H:%M:%S") if delivered_time else None,
            "order_estimated_delivery_date": estimated_delivery.strftime("%Y-%m-%d %H:%M:%S"),
        })

        # Items in this order (1 to 3 items)
        num_items = random.choices([1, 2, 3], weights=[0.82, 0.14, 0.04])[0]
        order_total = 0.0
        for item_idx in range(1, num_items + 1):
            prod = random.choice(products_data)
            base_p = next((bp for _, _, bp in PRODUCT_CATEGORIES if _ == prod["product_category_name"]), 120.0)
            price = round(max(15.0, np.random.normal(base_p, base_p * 0.25)), 2)
            freight = round(max(8.0, np.random.normal(22.0, 6.0)), 2)
            order_total += price + freight

            items_data.append({
                "order_id": order_id,
                "order_item_id": item_idx,
                "product_id": prod["product_id"],
                "seller_id": random.choice(seller_ids),
                "shipping_limit_date": (purchase_time + timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S"),
                "price": price,
                "freight_value": freight,
            })

        # Payments
        pay_type = random.choices(PAYMENT_TYPES, weights=PAYMENT_WEIGHTS)[0]
        installments = random.randint(1, 8) if pay_type == "credit_card" else 1
        payments_data.append({
            "order_id": order_id,
            "payment_sequential": 1,
            "payment_type": pay_type,
            "payment_installments": installments,
            "payment_value": round(order_total, 2),
        })

        # Reviews
        if order_status == "delivered":
            if is_late:
                score = random.choices([1, 2, 3, 4], weights=[0.60, 0.25, 0.10, 0.05])[0]
                msg = random.choice([
                    "Demorou muito para chegar, atrasou quase duas semanas.",
                    "Produto bom mas a entrega foi péssima e muito atrasada.",
                    "Atraso inaceitável na entrega.",
                ])
            else:
                score = random.choices([5, 4, 3, 2, 1], weights=[0.68, 0.20, 0.07, 0.03, 0.02])[0]
                msg = random.choice([
                    "Excelente produto, chegou antes do prazo previsto!",
                    "Muito satisfeito com a compra, recomendo a loja.",
                    "Tudo perfeito, recomendo fortemente.",
                    "Gostei bastante, produto de excelente qualidade.",
                ]) if score >= 4 else "Produto razoável."

            reviews_data.append({
                "review_id": f"rev_{uuid.uuid4().hex[:16]}",
                "order_id": order_id,
                "review_score": score,
                "review_comment_title": "Avaliação de compra" if score >= 4 else "Problema com entrega",
                "review_comment_message": msg,
                "review_creation_date": (delivered_time + timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S"),
                "review_answer_timestamp": (delivered_time + timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S"),
            })

    orders_df = pd.DataFrame(orders_data)
    items_df = pd.DataFrame(items_data)
    payments_df = pd.DataFrame(payments_data)
    reviews_df = pd.DataFrame(reviews_data)

    orders_df.to_csv(output_dir / "olist_orders_dataset.csv", index=False)
    items_df.to_csv(output_dir / "olist_order_items_dataset.csv", index=False)
    payments_df.to_csv(output_dir / "olist_order_payments_dataset.csv", index=False)
    reviews_df.to_csv(output_dir / "olist_order_reviews_dataset.csv", index=False)

    # 6. Geolocation
    geo_data = []
    for city, state, zip_prefix in BRAZILIAN_LOCATIONS:
        for _ in range(5):
            geo_data.append({
                "geolocation_zip_code_prefix": zip_prefix,
                "geolocation_lat": round(-23.55 + random.uniform(-5.0, 5.0), 6),
                "geolocation_lng": round(-46.63 + random.uniform(-5.0, 5.0), 6),
                "geolocation_city": city,
                "geolocation_state": state,
            })
    geo_df = pd.DataFrame(geo_data)
    geo_df.to_csv(output_dir / "olist_geolocation_dataset.csv", index=False)

    return {
        "customers": customers_df,
        "orders": orders_df,
        "order_items": items_df,
        "products": products_df,
        "order_payments": payments_df,
        "order_reviews": reviews_df,
        "sellers": sellers_df,
        "geolocation": geo_df,
        "product_category_translation": cat_df,
    }
