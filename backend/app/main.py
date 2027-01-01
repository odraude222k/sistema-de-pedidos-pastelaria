from fastapi import FastAPI

from app.auth.router import router as auth_router
from app.categories.routes import router as categories_router
from app.orders.routes import router as orders_router
from app.products.routes import router as products_router

app = FastAPI()

app.include_router(auth_router)
app.include_router(categories_router)
app.include_router(products_router)
app.include_router(orders_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
