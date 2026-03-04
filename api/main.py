from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
from api.db import engine
from pydantic import BaseModel
from sqlalchemy import text

app = FastAPI(title="Healthcare Analytics API", version="1.0.0")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"status": "ok", "service": "Healthcare Analytics API"}

@app.get("/metrics/total-revenue")
def total_revenue():
    df = pd.read_sql("SELECT COALESCE(SUM(revenue),0) AS total_revenue FROM fact_sales;", engine)
    return {"total_revenue": float(df.loc[0, "total_revenue"])}

@app.get("/metrics/top-medicines")
def top_medicines(limit: int = 10):
    q = """
    SELECT medicine_name, SUM(quantity) AS total_qty
    FROM fact_sales
    GROUP BY medicine_name
    ORDER BY total_qty DESC
    LIMIT %(limit)s;
    """
    df = pd.read_sql(q, engine, params={"limit": limit})
    return df.to_dict(orient="records")

@app.get("/alerts/low-stock")
def low_stock():
    df = pd.read_sql(
        "SELECT medicine_name, stock FROM dim_inventory WHERE low_stock_flag = true ORDER BY stock ASC;",
        engine
    )
    return df.to_dict(orient="records")

@app.get("/alerts/expiry-risk")
def expiry_risk():
    df = pd.read_sql(
        "SELECT medicine_name, expiry_date FROM dim_inventory WHERE expiry_risk_flag = true ORDER BY expiry_date ASC;",
        engine
    )
    # expiry_date becomes Timestamp; convert to string
    df["expiry_date"] = df["expiry_date"].astype(str)
    return df.to_dict(orient="records")

@app.get("/trends/monthly-revenue")
def monthly_revenue():
    q = """
    SELECT DATE_TRUNC('month', date) AS month, SUM(revenue) AS revenue
    FROM fact_sales
    GROUP BY month
    ORDER BY month;
    """
    df = pd.read_sql(q, engine)
    df["month"] = df["month"].astype(str)
    df["revenue"] = df["revenue"].astype(float)
    return df.to_dict(orient="records")

class SaleCreate(BaseModel):
    date: str          # "YYYY-MM-DD"
    medicine_name: str
    quantity: int
    price: float
    pharmacy_id: str

@app.post("/sales")
def create_sale(sale: SaleCreate):
    revenue = float(sale.quantity) * float(sale.price)

    q = text("""
        INSERT INTO fact_sales (date, medicine_name, quantity, price, pharmacy_id, revenue)
        VALUES (:date, :medicine_name, :quantity, :price, :pharmacy_id, :revenue)
    """)

    with engine.begin() as conn:
        conn.execute(q, {
            "date": sale.date,
            "medicine_name": sale.medicine_name,
            "quantity": sale.quantity,
            "price": sale.price,
            "pharmacy_id": sale.pharmacy_id,
            "revenue": revenue
        })

    return {"message": "✅ Sale added", "revenue": revenue}