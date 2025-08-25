from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Define Models
class Product(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    category: str
    price: float
    image: str
    description: str
    unit: str
    inStock: bool = True

class ProductCreate(BaseModel):
    name: str
    category: str
    price: float
    image: str
    description: str
    unit: str
    inStock: bool = True

class CartItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    productId: str
    quantity: int
    sessionId: str
    createdAt: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CartItemCreate(BaseModel):
    productId: str
    quantity: int
    sessionId: str

class CartItemUpdate(BaseModel):
    quantity: int

class Order(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    sessionId: str
    items: List[dict]
    totalAmount: float
    customerInfo: dict
    status: str = "pending"
    createdAt: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class OrderCreate(BaseModel):
    sessionId: str
    customerInfo: dict

# Sample products data
sample_products = [
    {
        "name": "Fresh Bananas",
        "category": "Fruits",
        "price": 2.99,
        "image": "https://images.unsplash.com/photo-1488459716781-31db52582fe9?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2Nzh8MHwxfHNlYXJjaHwxfHxmcnVpdHMlMjB2ZWdldGFibGVzfGVufDB8fHx8MTc1NjEzMDQ5NHww&ixlib=rb-4.1.0&q=85",
        "description": "Sweet and ripe bananas, perfect for smoothies or snacking",
        "unit": "per bunch"
    },
    {
        "name": "Mixed Vegetables",
        "category": "Vegetables",
        "price": 4.99,
        "image": "https://images.pexels.com/photos/1656666/pexels-photo-1656666.jpeg",
        "description": "Fresh mixed vegetables including carrots, bell peppers, and broccoli",
        "unit": "per bag"
    },
    {
        "name": "Fresh Apples",
        "category": "Fruits", 
        "price": 3.99,
        "image": "https://images.unsplash.com/photo-1653222439694-f7f84f69edf6?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2Nzh8MHwxfHNlYXJjaHwzfHxmcnVpdHMlMjB2ZWdldGFibGVzfGVufDB8fHx8MTc1NjEzMDQ5NHww&ixlib=rb-4.1.0&q=85",
        "description": "Crispy red apples, great for healthy snacking",
        "unit": "per lb"
    },
    {
        "name": "Orange Selection",
        "category": "Fruits",
        "price": 5.99,
        "image": "https://images.unsplash.com/photo-1653222439737-a377eb21c965?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2Nzh8MHwxfHNlYXJjaHw0fHxmcnVpdHMlMjB2ZWdldGFibGVzfGVufDB8fHx8MTc1NjEzMDQ5NHww&ixlib=rb-4.1.0&q=85",
        "description": "Fresh juicy oranges packed with vitamin C",
        "unit": "per bag"
    },
    {
        "name": "Premium Meat Selection",
        "category": "Meat",
        "price": 12.99,
        "image": "https://images.unsplash.com/photo-1745220416939-9e90558ee1f8?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2NzF8MHwxfHNlYXJjaHwxfHxmcmVzaCUyMGdyb2Nlcnl8ZW58MHx8fHwxNzU2MTMwNDg5fDA&ixlib=rb-4.1.0&q=85",
        "description": "Fresh premium quality meat cuts",
        "unit": "per lb"
    },
    {
        "name": "Fresh Lettuce",
        "category": "Vegetables",
        "price": 1.99,
        "image": "https://images.pexels.com/photos/1660027/pexels-photo-1660027.jpeg",
        "description": "Crispy fresh lettuce perfect for salads",
        "unit": "per head"
    },
    {
        "name": "Milk - Whole",
        "category": "Dairy",
        "price": 3.49,
        "image": "https://images.unsplash.com/photo-1670680901600-8b2b1856ce3c?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2NzF8MHwxfHNlYXJjaHwzfHxmcmVzaCUyMGdyb2Nlcnl8ZW58MHx8fHwxNzU2MTMwNDg5fDA&ixlib=rb-4.1.0&q=85",
        "description": "Fresh whole milk, perfect for cereal and cooking",
        "unit": "1 gallon"
    },
    {
        "name": "Grocery Essentials",
        "category": "Pantry",
        "price": 8.99,
        "image": "https://images.unsplash.com/photo-1714224247661-ee250f55a842?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2NzF8MHwxfHNlYXJjaHw0fHxmcmVzaCUyMGdyb2Nlcnl8ZW58MHx8fHwxNzU2MTMwNDg5fDA&ixlib=rb-4.1.0&q=85",
        "description": "Essential grocery items and pantry staples",
        "unit": "bundle"
    }
]

@api_router.on_event("startup")
async def startup_event():
    # Initialize products collection with sample data if empty
    product_count = await db.products.count_documents({})
    if product_count == 0:
        products_to_insert = []
        for product_data in sample_products:
            product = Product(**product_data)
            products_to_insert.append(product.dict())
        await db.products.insert_many(products_to_insert)
        print("Sample products added to database")

# Product routes
@api_router.get("/products", response_model=List[Product])
async def get_products(category: Optional[str] = None):
    query = {}
    if category:
        query["category"] = category
    products = await db.products.find(query).to_list(100)
    return [Product(**product) for product in products]

@api_router.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: str):
    product = await db.products.find_one({"id": product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return Product(**product)

@api_router.get("/categories")
async def get_categories():
    categories = await db.products.distinct("category")
    return {"categories": categories}

# Cart routes
@api_router.post("/cart/items", response_model=CartItem)
async def add_to_cart(item: CartItemCreate):
    # Check if product exists
    product = await db.products.find_one({"id": item.productId})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Check if item already in cart for this session
    existing_item = await db.cart_items.find_one({"productId": item.productId, "sessionId": item.sessionId})
    
    if existing_item:
        # Update quantity
        new_quantity = existing_item["quantity"] + item.quantity
        await db.cart_items.update_one(
            {"id": existing_item["id"]}, 
            {"$set": {"quantity": new_quantity}}
        )
        existing_item["quantity"] = new_quantity
        return CartItem(**existing_item)
    else:
        # Create new cart item
        cart_item = CartItem(**item.dict())
        await db.cart_items.insert_one(cart_item.dict())
        return cart_item

@api_router.get("/cart/{session_id}")
async def get_cart(session_id: str):
    cart_items = await db.cart_items.find({"sessionId": session_id}).to_list(100)
    
    # Get product details for each cart item
    cart_with_products = []
    for item in cart_items:
        product = await db.products.find_one({"id": item["productId"]})
        if product:
            cart_with_products.append({
                "id": item["id"],
                "productId": item["productId"],
                "quantity": item["quantity"],
                "product": Product(**product).dict()
            })
    
    return {"items": cart_with_products}

@api_router.put("/cart/items/{item_id}", response_model=CartItem)
async def update_cart_item(item_id: str, update: CartItemUpdate):
    result = await db.cart_items.update_one(
        {"id": item_id},
        {"$set": {"quantity": update.quantity}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Cart item not found")
    
    updated_item = await db.cart_items.find_one({"id": item_id})
    return CartItem(**updated_item)

@api_router.delete("/cart/items/{item_id}")
async def remove_from_cart(item_id: str):
    result = await db.cart_items.delete_one({"id": item_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Cart item not found")
    
    return {"message": "Item removed from cart"}

@api_router.delete("/cart/{session_id}")
async def clear_cart(session_id: str):
    await db.cart_items.delete_many({"sessionId": session_id})
    return {"message": "Cart cleared"}

# Order routes
@api_router.post("/orders", response_model=Order)
async def create_order(order_data: OrderCreate):
    # Get cart items
    cart_items = await db.cart_items.find({"sessionId": order_data.sessionId}).to_list(100)
    
    if not cart_items:
        raise HTTPException(status_code=400, detail="Cart is empty")
    
    # Calculate total and prepare order items
    total_amount = 0
    order_items = []
    
    for item in cart_items:
        product = await db.products.find_one({"id": item["productId"]})
        if product:
            item_total = product["price"] * item["quantity"]
            total_amount += item_total
            order_items.append({
                "productId": item["productId"],
                "productName": product["name"],
                "price": product["price"],
                "quantity": item["quantity"],
                "total": item_total
            })
    
    # Create order
    order = Order(
        sessionId=order_data.sessionId,
        items=order_items,
        totalAmount=round(total_amount, 2),
        customerInfo=order_data.customerInfo
    )
    
    await db.orders.insert_one(order.dict())
    
    # Clear cart after successful order
    await db.cart_items.delete_many({"sessionId": order_data.sessionId})
    
    return order

@api_router.get("/")
async def root():
    return {"message": "QuickBasket Grocery Store API"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()