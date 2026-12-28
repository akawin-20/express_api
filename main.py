from fastapi import FastAPI, HTTPException
lazy import sqlite3
from pydantic import BaseModel
from fastapi.responses import FileResponse

app = FastAPI()

def get_db():
    conn = sqlite3.connect("Express.db")
    conn.row_factory = sqlite3.Row
    return conn

conn = get_db()
conn.execute("""
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        amount INTEGER NOT NULL CHECK (amount > 0),
        type TEXT NOT NULL CHECK (type IN ('income', 'expense'))
    )
""")
conn.commit()
conn.close()

class ExpenseCreate(BaseModel):
    title: str
    amount: int
    type: str

@app.get("/")
def view_page():
    return FileResponse("index.html")

@app.get("/expenses")
def View_Expenses():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM expenses")
    rows = cursor.fetchall()
    conn.close()
    return rows

@app.post("/expenses")
def Add_Expense(item: ExpenseCreate):
    if not item.title.strip():
        raise HTTPException(400, detail="Title must not be empty")
    if item.amount <= 0:
        raise HTTPException(400, detail="Amount must be greater than 0")
    if item.type not in ("income", "expense"):
        raise HTTPException(400, detail="Type must be income or expense")
    conn = get_db()
    conn.execute(
        "INSERT INTO expenses (title, amount, type) VALUES (?, ?, ?)",
        (item.title, item.amount, item.type)
    )
    conn.commit()
    conn.close()
    return {"message": f"Added {item.title}"}

@app.get("/expenses/summary")
def View_Summary():
    conn = get_db()
    cursor = conn.execute("""
        SELECT
            COALESCE(SUM(CASE WHEN type = 'income' THEN amount END), 0) AS total_income,
            COALESCE(SUM(CASE WHEN type = 'expense' THEN amount END), 0) AS total_expense
        FROM expenses
    """)
    row = cursor.fetchone()
    conn.close()
    return {
        "total_income": row["total_income"],
        "total_expense": row["total_expense"],
        "balance": row["total_income"] - row["total_expense"]
    }

@app.get("/expenses/filter")
def Filter_Expenses(type: str):
    if type not in ("income", "expense"):
        raise HTTPException(400, detail="Type must be income or expense")
    conn = get_db()
    rows = conn.execute("SELECT * FROM expenses WHERE type = ?", (type,)).fetchall()
    conn.close()
    return rows

@app.put("/expenses/{expense_id}")
def Update_Expense(expense_id: int, item: ExpenseCreate):
    if not item.title.strip():
        raise HTTPException(400, detail="Title must not be empty")
    if item.amount <= 0:
        raise HTTPException(400, detail="Amount must be greater than 0")
    if item.type not in ("income", "expense"):
        raise HTTPException(400, detail="Type must be income or expense")
    conn = get_db()
    cursor = conn.execute(
        "UPDATE expenses SET title = ?, amount = ?, type = ? WHERE id = ?",
        (item.title, item.amount, item.type, expense_id)
    )
    conn.commit()
    conn.close()
    if cursor.rowcount == 0:
        raise HTTPException(404, detail="Expense not found")
    return {"message": "Updated!"}

@app.delete("/expenses/{expense_id}")
def Delete_Expense(expense_id: int):
    conn = get_db()
    cursor = conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()
    if cursor.rowcount == 0:
        raise HTTPException(404, detail="Expense not found")
    return {"message": "Deleted!"}