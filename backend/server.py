from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from bson import ObjectId
import os
import logging
import random
import base64
import httpx
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Hardcoded admin emails
ADMIN_EMAILS = os.getenv("ADMIN_EMAILS", "admin@duragoods.com,founder@duragoods.com").split(",")

# Secret for sessions (in production, use environment variable)
SESSION_SECRET = os.getenv("SESSION_SECRET")
if not SESSION_SECRET:
    raise ValueError("SESSION_SECRET environment variable must be set")

# Create the main app
app = FastAPI(title="DuraGoods API")
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============== MODELS ==============

class PyObjectId(str):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return str(v)

class OTPRequest(BaseModel):
    email: EmailStr

class OTPVerify(BaseModel):
    email: EmailStr
    otp: str

class User(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    email: EmailStr
    name: Optional[str] = None
    phone: Optional[str] = None
    addresses: List[Dict[str, str]] = []
    wishlist: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}

class Product(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    name: str
    description: str
    price: float
    original_price: Optional[float] = None
    category: str
    images: List[str] = []  # base64 encoded images
    stock: int = 100
    features: List[str] = []
    ratings: float = 0.0
    review_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}

class Category(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    name: str
    description: str
    image: str  # base64
    product_count: int = 0
    
    class Config:
        populate_by_name = True

class CartItem(BaseModel):
    product_id: str
    quantity: int
    price: float

class Cart(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    user_id: str
    items: List[CartItem] = []
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True

class OrderItem(BaseModel):
    product_id: str
    product_name: str
    quantity: int
    price: float
    image: Optional[str] = None

class ShippingAddress(BaseModel):
    name: str
    phone: str
    address: str
    city: str
    state: str
    pincode: str

class Order(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    order_number: Optional[str] = None
    user_id: str
    items: List[OrderItem]
    total: float
    discount: float = 0.0
    final_total: float
    payment_method: str  # "COD" or "MOCK"
    payment_status: str = "pending"  # pending, paid, failed
    status: str = "placed"  # placed, confirmed, shipped, delivered, cancelled
    shipping_address: ShippingAddress
    coupon_code: Optional[str] = None
    tracking_updates: List[Dict[str, Any]] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True

class Review(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    user_id: str
    user_name: str
    product_id: str
    rating: int
    comment: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True

class Coupon(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    code: str
    discount_percent: int
    min_order: float
    max_discount: float
    expires_at: datetime
    usage_count: int = 0
    max_usage: int = 1000
    active: bool = True
    
    class Config:
        populate_by_name = True

# Request/Response Models
class AddToCartRequest(BaseModel):
    product_id: str
    quantity: int = 1

class UpdateCartRequest(BaseModel):
    product_id: str
    quantity: int

class CreateOrderRequest(BaseModel):
    items: List[OrderItem]
    total: float
    payment_method: str
    shipping_address: ShippingAddress
    coupon_code: Optional[str] = None

class AddReviewRequest(BaseModel):
    product_id: str
    rating: int
    comment: str

class CreateProductRequest(BaseModel):
    name: str
    description: str
    price: float
    original_price: Optional[float] = None
    category: str
    images: List[str]
    stock: int = 100
    features: List[str] = []

class UpdateOrderStatusRequest(BaseModel):
    status: str
    tracking_message: Optional[str] = None

# ============== HELPER FUNCTIONS ==============

async def generate_otp(email: str):
    """Generate and store OTP"""
    otp = str(random.randint(100000, 999999))
    expires_at = datetime.utcnow() + timedelta(minutes=5)
    
    await db.otps.update_one(
        {"email": email},
        {
            "$set": {
                "otp": otp,
                "expires_at": expires_at,
                "verified": False
            }
        },
        upsert=True
    )
    
    # In production, send email here
    logger.info(f"OTP for {email}: {otp}")
    return otp

async def verify_otp(email: str, otp: str) -> bool:
    """Verify OTP"""
    otp_doc = await db.otps.find_one({"email": email, "otp": otp})
    
    if not otp_doc:
        return False
    
    if otp_doc["expires_at"] < datetime.utcnow():
        return False
    
    if otp_doc.get("verified", False):
        return False
    
    # Mark as verified
    await db.otps.update_one(
        {"email": email, "otp": otp},
        {"$set": {"verified": True}}
    )
    
    return True

async def get_or_create_user(email: str) -> User:
    """Get existing user or create new one"""
    user_doc = await db.users.find_one({"email": email})
    
    if user_doc:
        user_doc["_id"] = str(user_doc["_id"])
        return User(**user_doc)
    
    # Create new user
    user = User(email=email)
    user_dict = user.dict(by_alias=True, exclude={"id"})
    result = await db.users.insert_one(user_dict)
    user_dict["_id"] = str(result.inserted_id)
    return User(**user_dict)

def is_admin(email: str) -> bool:
    """Check if user is admin"""
    return email in ADMIN_EMAILS

async def url_to_base64(url: str) -> str:
    """Convert image URL to base64"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            response.raise_for_status()
            image_data = response.content
            base64_data = base64.b64encode(image_data).decode('utf-8')
            # Detect content type
            content_type = response.headers.get('content-type', 'image/jpeg')
            return f"data:{content_type};base64,{base64_data}"
    except Exception as e:
        logger.error(f"Error converting URL to base64: {e}")
        return ""

# ============== AUTH ENDPOINTS ==============

@api_router.post("/auth/send-otp")
async def send_otp(request: OTPRequest):
    """Send OTP to email"""
    try:
        otp = await generate_otp(request.email)
        
        # TODO: In production, integrate with email service (SendGrid, AWS SES, etc.)
        # For MVP/Testing: Return OTP in response (REMOVE THIS IN PRODUCTION)
        return {
            "success": True,
            "message": f"OTP sent to {request.email}. For testing, check the app or logs.",
            "otp": otp,  # ⚠️ DEVELOPMENT ONLY - Remove in production
            "dev_mode": True,
            "instructions": f"Your OTP is: {otp}. Valid for 5 minutes."
        }
    except Exception as e:
        logger.error(f"Error sending OTP: {e}")
        raise HTTPException(status_code=500, detail="Failed to send OTP")

@api_router.post("/auth/verify-otp")
async def verify_otp_endpoint(request: OTPVerify):
    """Verify OTP and login/signup user"""
    try:
        is_valid = await verify_otp(request.email, request.otp)
        
        if not is_valid:
            raise HTTPException(status_code=400, detail="Invalid or expired OTP")
        
        user = await get_or_create_user(request.email)
        
        return {
            "success": True,
            "message": "Login successful",
            "user": user.dict(by_alias=True),
            "is_admin": is_admin(request.email)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error verifying OTP: {e}")
        raise HTTPException(status_code=500, detail="Failed to verify OTP")

@api_router.get("/auth/me")
async def get_current_user(email: str):
    """Get current user details"""
    try:
        user_doc = await db.users.find_one({"email": email})
        if not user_doc:
            raise HTTPException(status_code=404, detail="User not found")
        
        user_doc["_id"] = str(user_doc["_id"])
        return {
            "user": User(**user_doc).dict(by_alias=True),
            "is_admin": is_admin(email)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user: {e}")
        raise HTTPException(status_code=500, detail="Failed to get user")

# ============== PRODUCT ENDPOINTS ==============

@api_router.get("/products")
async def get_products(category: Optional[str] = None, search: Optional[str] = None, skip: int = 0, limit: int = 20):
    """Get products with filters"""
    try:
        query = {}
        if category:
            query["category"] = category
        if search:
            query["name"] = {"$regex": search, "$options": "i"}
        
        products = await db.products.find(query).skip(skip).limit(limit).to_list(limit)
        
        for product in products:
            product["_id"] = str(product["_id"])
        
        return {"products": products}
    except Exception as e:
        logger.error(f"Error getting products: {e}")
        raise HTTPException(status_code=500, detail="Failed to get products")

@api_router.get("/products/{product_id}")
async def get_product(product_id: str):
    """Get single product"""
    try:
        if not ObjectId.is_valid(product_id):
            raise HTTPException(status_code=400, detail="Invalid product ID")
        
        product = await db.products.find_one({"_id": ObjectId(product_id)})
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        
        product["_id"] = str(product["_id"])
        
        # Get reviews
        reviews = await db.reviews.find({"product_id": product_id}).to_list(100)
        for review in reviews:
            review["_id"] = str(review["_id"])
        
        return {
            "product": product,
            "reviews": reviews
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting product: {e}")
        raise HTTPException(status_code=500, detail="Failed to get product")

@api_router.get("/categories")
async def get_categories():
    """Get all categories"""
    try:
        categories = await db.categories.find().to_list(100)
        for category in categories:
            category["_id"] = str(category["_id"])
        return {"categories": categories}
    except Exception as e:
        logger.error(f"Error getting categories: {e}")
        raise HTTPException(status_code=500, detail="Failed to get categories")

# ============== CART ENDPOINTS ==============

@api_router.get("/cart")
async def get_cart(user_id: str):
    """Get user's cart"""
    try:
        cart = await db.carts.find_one({"user_id": user_id})
        if not cart:
            return {"cart": {"items": [], "total": 0}}
        
        cart["_id"] = str(cart["_id"])
        
        # Get product details for each item - optimized batch query
        items_with_details = []
        total = 0
        
        if cart.get("items"):
            # Batch fetch all products at once
            product_ids = [ObjectId(item["product_id"]) for item in cart["items"]]
            products = await db.products.find({"_id": {"$in": product_ids}}).to_list(100)
            products_dict = {str(p["_id"]): p for p in products}
            
            for item in cart["items"]:
                product = products_dict.get(item["product_id"])
                if product:
                    product["_id"] = str(product["_id"])
                    items_with_details.append({
                        **item,
                        "product": product
                    })
                    total += item["price"] * item["quantity"]
        
        return {
            "cart": {
                "items": items_with_details,
                "total": total
            }
        }
    except Exception as e:
        logger.error(f"Error getting cart: {e}")
        raise HTTPException(status_code=500, detail="Failed to get cart")

@api_router.post("/cart/add")
async def add_to_cart(request: AddToCartRequest, user_id: str):
    """Add item to cart"""
    try:
        # Get product
        product = await db.products.find_one({"_id": ObjectId(request.product_id)})
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        
        # Get or create cart
        cart = await db.carts.find_one({"user_id": user_id})
        
        if not cart:
            cart = {
                "user_id": user_id,
                "items": [],
                "updated_at": datetime.utcnow()
            }
        
        # Check if item already in cart
        existing_item = None
        for item in cart.get("items", []):
            if item["product_id"] == request.product_id:
                existing_item = item
                break
        
        if existing_item:
            existing_item["quantity"] += request.quantity
        else:
            cart.setdefault("items", []).append({
                "product_id": request.product_id,
                "quantity": request.quantity,
                "price": product["price"]
            })
        
        cart["updated_at"] = datetime.utcnow()
        
        await db.carts.update_one(
            {"user_id": user_id},
            {"$set": cart},
            upsert=True
        )
        
        return {"success": True, "message": "Item added to cart"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding to cart: {e}")
        raise HTTPException(status_code=500, detail="Failed to add to cart")

@api_router.put("/cart/update")
async def update_cart(request: UpdateCartRequest, user_id: str):
    """Update cart item quantity"""
    try:
        cart = await db.carts.find_one({"user_id": user_id})
        if not cart:
            raise HTTPException(status_code=404, detail="Cart not found")
        
        if request.quantity <= 0:
            # Remove item
            cart["items"] = [item for item in cart["items"] if item["product_id"] != request.product_id]
        else:
            # Update quantity
            for item in cart["items"]:
                if item["product_id"] == request.product_id:
                    item["quantity"] = request.quantity
                    break
        
        cart["updated_at"] = datetime.utcnow()
        
        await db.carts.update_one(
            {"user_id": user_id},
            {"$set": cart}
        )
        
        return {"success": True, "message": "Cart updated"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating cart: {e}")
        raise HTTPException(status_code=500, detail="Failed to update cart")

@api_router.delete("/cart/remove")
async def remove_from_cart(product_id: str, user_id: str):
    """Remove item from cart"""
    try:
        await db.carts.update_one(
            {"user_id": user_id},
            {"$pull": {"items": {"product_id": product_id}}}
        )
        return {"success": True, "message": "Item removed from cart"}
    except Exception as e:
        logger.error(f"Error removing from cart: {e}")
        raise HTTPException(status_code=500, detail="Failed to remove from cart")

# ============== ORDER ENDPOINTS ==============

@api_router.post("/orders/create")
async def create_order(request: CreateOrderRequest, user_id: str):
    """Create new order"""
    try:
        # Validate coupon if provided
        discount = 0
        if request.coupon_code:
            coupon = await db.coupons.find_one({"code": request.coupon_code, "active": True})
            if coupon and coupon["expires_at"] > datetime.utcnow():
                if request.total >= coupon["min_order"]:
                    discount = min((request.total * coupon["discount_percent"] / 100), coupon["max_discount"])
        
        final_total = request.total - discount
        
        # Generate order number
        order_number = f"DG{datetime.utcnow().strftime('%Y%m%d')}{random.randint(1000, 9999)}"
        
        order = {
            "order_number": order_number,
            "user_id": user_id,
            "items": [item.dict() for item in request.items],
            "total": request.total,
            "discount": discount,
            "final_total": final_total,
            "payment_method": request.payment_method,
            "payment_status": "paid" if request.payment_method == "MOCK" else "pending",
            "status": "placed",
            "shipping_address": request.shipping_address.dict(),
            "coupon_code": request.coupon_code,
            "tracking_updates": [{
                "status": "placed",
                "message": "Order placed successfully",
                "timestamp": datetime.utcnow().isoformat()
            }],
            "created_at": datetime.utcnow()
        }
        
        result = await db.orders.insert_one(order)
        order["_id"] = str(result.inserted_id)
        
        # Clear cart
        await db.carts.update_one(
            {"user_id": user_id},
            {"$set": {"items": []}}
        )
        
        return {
            "success": True,
            "message": "Order created successfully",
            "order": order
        }
    except Exception as e:
        logger.error(f"Error creating order: {e}")
        raise HTTPException(status_code=500, detail="Failed to create order")

@api_router.get("/orders")
async def get_orders(user_id: str):
    """Get user's orders"""
    try:
        orders = await db.orders.find({"user_id": user_id}).sort("created_at", -1).to_list(100)
        for order in orders:
            order["_id"] = str(order["_id"])
        return {"orders": orders}
    except Exception as e:
        logger.error(f"Error getting orders: {e}")
        raise HTTPException(status_code=500, detail="Failed to get orders")

@api_router.get("/orders/{order_id}")
async def get_order(order_id: str, user_id: str):
    """Get single order"""
    try:
        if not ObjectId.is_valid(order_id):
            raise HTTPException(status_code=400, detail="Invalid order ID")
        
        order = await db.orders.find_one({"_id": ObjectId(order_id), "user_id": user_id})
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        
        order["_id"] = str(order["_id"])
        return {"order": order}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting order: {e}")
        raise HTTPException(status_code=500, detail="Failed to get order")

# ============== WISHLIST ENDPOINTS ==============

@api_router.post("/wishlist/add")
async def add_to_wishlist(product_id: str, user_id: str):
    """Add product to wishlist"""
    try:
        await db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$addToSet": {"wishlist": product_id}}
        )
        return {"success": True, "message": "Added to wishlist"}
    except Exception as e:
        logger.error(f"Error adding to wishlist: {e}")
        raise HTTPException(status_code=500, detail="Failed to add to wishlist")

@api_router.get("/wishlist")
async def get_wishlist(user_id: str):
    """Get user's wishlist"""
    try:
        user = await db.users.find_one({"_id": ObjectId(user_id)})
        if not user:
            return {"products": []}
        
        wishlist_ids = user.get("wishlist", [])
        if not wishlist_ids:
            return {"products": []}
        
        # Batch fetch all products at once using $in operator
        valid_ids = [ObjectId(pid) for pid in wishlist_ids if ObjectId.is_valid(pid)]
        products = await db.products.find({"_id": {"$in": valid_ids}}).to_list(100)
        
        for product in products:
            product["_id"] = str(product["_id"])
        
        return {"products": products}
    except Exception as e:
        logger.error(f"Error getting wishlist: {e}")
        raise HTTPException(status_code=500, detail="Failed to get wishlist")

@api_router.delete("/wishlist/remove")
async def remove_from_wishlist(product_id: str, user_id: str):
    """Remove from wishlist"""
    try:
        await db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$pull": {"wishlist": product_id}}
        )
        return {"success": True, "message": "Removed from wishlist"}
    except Exception as e:
        logger.error(f"Error removing from wishlist: {e}")
        raise HTTPException(status_code=500, detail="Failed to remove from wishlist")

# ============== REVIEW ENDPOINTS ==============

@api_router.post("/reviews")
async def add_review(request: AddReviewRequest, user_id: str):
    """Add product review"""
    try:
        user = await db.users.find_one({"_id": ObjectId(user_id)})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        review = {
            "user_id": user_id,
            "user_name": user.get("name", user.get("email", "Anonymous")),
            "product_id": request.product_id,
            "rating": request.rating,
            "comment": request.comment,
            "created_at": datetime.utcnow()
        }
        
        await db.reviews.insert_one(review)
        
        # Update product rating
        reviews = await db.reviews.find({"product_id": request.product_id}).to_list(1000)
        avg_rating = sum(r["rating"] for r in reviews) / len(reviews)
        
        await db.products.update_one(
            {"_id": ObjectId(request.product_id)},
            {
                "$set": {
                    "ratings": round(avg_rating, 1),
                    "review_count": len(reviews)
                }
            }
        )
        
        return {"success": True, "message": "Review added"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding review: {e}")
        raise HTTPException(status_code=500, detail="Failed to add review")

# ============== ADMIN ENDPOINTS ==============

@api_router.post("/admin/products")
async def create_product(request: CreateProductRequest, admin_email: str):
    """Create new product (admin only)"""
    try:
        if not is_admin(admin_email):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        product = request.dict()
        product["created_at"] = datetime.utcnow()
        product["ratings"] = 0.0
        product["review_count"] = 0
        
        result = await db.products.insert_one(product)
        product["_id"] = str(result.inserted_id)
        
        # Update category count
        await db.categories.update_one(
            {"name": request.category},
            {"$inc": {"product_count": 1}}
        )
        
        return {"success": True, "message": "Product created", "product": product}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating product: {e}")
        raise HTTPException(status_code=500, detail="Failed to create product")

@api_router.put("/admin/products/{product_id}")
async def update_product(product_id: str, request: CreateProductRequest, admin_email: str):
    """Update product (admin only)"""
    try:
        if not is_admin(admin_email):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        if not ObjectId.is_valid(product_id):
            raise HTTPException(status_code=400, detail="Invalid product ID")
        
        await db.products.update_one(
            {"_id": ObjectId(product_id)},
            {"$set": request.dict()}
        )
        
        return {"success": True, "message": "Product updated"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating product: {e}")
        raise HTTPException(status_code=500, detail="Failed to update product")

@api_router.delete("/admin/products/{product_id}")
async def delete_product(product_id: str, admin_email: str):
    """Delete product (admin only)"""
    try:
        if not is_admin(admin_email):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        if not ObjectId.is_valid(product_id):
            raise HTTPException(status_code=400, detail="Invalid product ID")
        
        product = await db.products.find_one({"_id": ObjectId(product_id)})
        if product:
            await db.categories.update_one(
                {"name": product["category"]},
                {"$inc": {"product_count": -1}}
            )
        
        await db.products.delete_one({"_id": ObjectId(product_id)})
        
        return {"success": True, "message": "Product deleted"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting product: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete product")

@api_router.get("/admin/orders")
async def get_all_orders(admin_email: str, skip: int = 0, limit: int = 50):
    """Get all orders (admin only)"""
    try:
        if not is_admin(admin_email):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        orders = await db.orders.find().sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
        for order in orders:
            order["_id"] = str(order["_id"])
        
        return {"orders": orders}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting orders: {e}")
        raise HTTPException(status_code=500, detail="Failed to get orders")

@api_router.put("/admin/orders/{order_id}/status")
async def update_order_status(order_id: str, request: UpdateOrderStatusRequest, admin_email: str):
    """Update order status (admin only)"""
    try:
        if not is_admin(admin_email):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        if not ObjectId.is_valid(order_id):
            raise HTTPException(status_code=400, detail="Invalid order ID")
        
        update_data = {
            "status": request.status
        }
        
        tracking_update = {
            "status": request.status,
            "message": request.tracking_message or f"Order {request.status}",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await db.orders.update_one(
            {"_id": ObjectId(order_id)},
            {
                "$set": update_data,
                "$push": {"tracking_updates": tracking_update}
            }
        )
        
        return {"success": True, "message": "Order status updated"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating order: {e}")
        raise HTTPException(status_code=500, detail="Failed to update order")

@api_router.get("/admin/analytics")
async def get_analytics(admin_email: str):
    """Get basic analytics (admin only)"""
    try:
        if not is_admin(admin_email):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        total_users = await db.users.count_documents({})
        total_products = await db.products.count_documents({})
        total_orders = await db.orders.count_documents({})
        
        # Revenue calculation - optimized with aggregation pipeline
        revenue_result = await db.orders.aggregate([
            {"$match": {"payment_status": "paid"}},
            {"$group": {"_id": None, "total": {"$sum": "$final_total"}}}
        ]).to_list(1)
        total_revenue = revenue_result[0]["total"] if revenue_result else 0
        
        # Recent orders
        recent_orders = await db.orders.find().sort("created_at", -1).limit(5).to_list(5)
        for order in recent_orders:
            order["_id"] = str(order["_id"])
        
        return {
            "total_users": total_users,
            "total_products": total_products,
            "total_orders": total_orders,
            "total_revenue": total_revenue,
            "recent_orders": recent_orders
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting analytics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get analytics")

# ============== COUPON ENDPOINTS ==============

@api_router.post("/coupons/validate")
async def validate_coupon(code: str, total: float):
    """Validate coupon code"""
    try:
        coupon = await db.coupons.find_one({"code": code.upper(), "active": True})
        
        if not coupon:
            raise HTTPException(status_code=404, detail="Invalid coupon code")
        
        if coupon["expires_at"] < datetime.utcnow():
            raise HTTPException(status_code=400, detail="Coupon expired")
        
        if total < coupon["min_order"]:
            raise HTTPException(status_code=400, detail=f"Minimum order amount is ₹{coupon['min_order']}")
        
        discount = min((total * coupon["discount_percent"] / 100), coupon["max_discount"])
        
        return {
            "valid": True,
            "discount": discount,
            "code": code.upper()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating coupon: {e}")
        raise HTTPException(status_code=500, detail="Failed to validate coupon")

# ============== SEEDING ENDPOINT ==============

@api_router.post("/seed-data")
async def seed_data():
    """Seed initial data"""
    try:
        # Check if already seeded
        existing_products = await db.products.count_documents({})
        if existing_products > 0:
            return {"message": "Data already seeded"}
        
        logger.info("Starting data seeding...")
        
        # Image URLs from vision agent
        image_urls = [
            "https://images.unsplash.com/photo-1638777882347-4b26888a3c24?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2NDN8MHwxfHNlYXJjaHwxfHxjaWdhcmV0dGUlMjBsaWdodGVyfGVufDB8fHx8MTc2NjY5NDYyNXww&ixlib=rb-4.1.0&q=85",
            "https://images.pexels.com/photos/568785/pexels-photo-568785.jpeg",
            "https://images.pexels.com/photos/582635/pexels-photo-582635.jpeg",
            "https://images.unsplash.com/photo-1762613875432-1b80b1682905?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2Nzd8MHwxfHNlYXJjaHwxfHxzdHJlc3MlMjBiYWxsfGVufDB8fHx8MTc2NjY5NDYzMHww&ixlib=rb-4.1.0&q=85",
            "https://images.unsplash.com/photo-1670286506326-9e3b446a2974?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2Mzl8MHwxfHNlYXJjaHwyfHxzcXVlZXplJTIwdG95fGVufDB8fHx8MTc2NjY5NDYzNnww&ixlib=rb-4.1.0&q=85",
            "https://images.unsplash.com/photo-1752350434884-81aef2377b6e?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2Mzl8MHwxfHNlYXJjaHw0fHxzcXVlZXplJTIwdG95fGVufDB8fHx8MTc2NjY5NDYzNnww&ixlib=rb-4.1.0&q=85",
            "https://images.unsplash.com/photo-1660406734595-06458af8e5c5?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2Njd8MHwxfHNlYXJjaHwxfHxsaWZlc3R5bGUlMjBhY2Nlc3Nvcmllc3xlbnwwfHx8fDE3NjY2OTQ2NDF8MA&ixlib=rb-4.1.0&q=85",
            "https://images.unsplash.com/photo-1758798689719-5b554ac3b65a?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2Njd8MHwxfHNlYXJjaHw0fHxsaWZlc3R5bGUlMjBhY2Nlc3Nvcmllc3xlbnwwfHx8fDE3NjY2OTQ2NDF8MA&ixlib=rb-4.1.0&q=85"
        ]
        
        # Convert images to base64
        logger.info("Converting images to base64...")
        base64_images = []
        for url in image_urls:
            base64_img = await url_to_base64(url)
            if base64_img:
                base64_images.append(base64_img)
        
        logger.info(f"Converted {len(base64_images)} images")
        
        # Create categories
        categories = [
            {
                "name": "Lighters",
                "description": "Stylish and durable cigarette lighters",
                "image": base64_images[0] if len(base64_images) > 0 else "",
                "product_count": 3
            },
            {
                "name": "Stress Balls",
                "description": "Fun and therapeutic stress relief balls",
                "image": base64_images[3] if len(base64_images) > 3 else "",
                "product_count": 3
            },
            {
                "name": "Lifestyle",
                "description": "Everyday utility and lifestyle products",
                "image": base64_images[6] if len(base64_images) > 6 else "",
                "product_count": 2
            }
        ]
        
        await db.categories.insert_many(categories)
        logger.info("Categories created")
        
        # Create products
        products = [
            {
                "name": "Premium Zippo-Style Lighter",
                "description": "Classic zippo-style lighter with sleek metal finish. Refillable and built to last. Perfect for everyday use.",
                "price": 149,
                "original_price": 299,
                "category": "Lighters",
                "images": [base64_images[0]] if len(base64_images) > 0 else [],
                "stock": 50,
                "features": ["Refillable", "Metal body", "Windproof", "Classic design"],
                "ratings": 4.5,
                "review_count": 0,
                "created_at": datetime.utcnow()
            },
            {
                "name": "Electronic Arc Lighter",
                "description": "Modern electric arc lighter. USB rechargeable, windproof, and eco-friendly. No fuel needed!",
                "price": 199,
                "original_price": 399,
                "category": "Lighters",
                "images": [base64_images[1]] if len(base64_images) > 1 else [],
                "stock": 40,
                "features": ["USB Rechargeable", "Eco-friendly", "Windproof", "Long battery life"],
                "ratings": 4.7,
                "review_count": 0,
                "created_at": datetime.utcnow()
            },
            {
                "name": "Torch Flame Lighter",
                "description": "Powerful torch flame lighter. Adjustable flame, refillable, and perfect for outdoor use.",
                "price": 129,
                "original_price": 249,
                "category": "Lighters",
                "images": [base64_images[2]] if len(base64_images) > 2 else [],
                "stock": 60,
                "features": ["Adjustable flame", "Refillable", "Portable", "Safety lock"],
                "ratings": 4.3,
                "review_count": 0,
                "created_at": datetime.utcnow()
            },
            {
                "name": "Smiley Stress Ball",
                "description": "Cheerful yellow smiley stress ball. Soft, squeezable, and perfect for stress relief during exams or work.",
                "price": 79,
                "original_price": 149,
                "category": "Stress Balls",
                "images": [base64_images[3]] if len(base64_images) > 3 else [],
                "stock": 100,
                "features": ["Soft material", "Portable", "Durable", "Cheerful design"],
                "ratings": 4.6,
                "review_count": 0,
                "created_at": datetime.utcnow()
            },
            {
                "name": "Colorful Squeeze Toy Set",
                "description": "Set of 3 colorful squeeze toys in vibrant colors. Great for fidgeting, stress relief, and fun!",
                "price": 199,
                "original_price": 399,
                "category": "Stress Balls",
                "images": [base64_images[4]] if len(base64_images) > 4 else [],
                "stock": 75,
                "features": ["Set of 3", "Multiple colors", "Durable", "Portable"],
                "ratings": 4.8,
                "review_count": 0,
                "created_at": datetime.utcnow()
            },
            {
                "name": "Modern Sphere Stress Ball",
                "description": "Contemporary blue layered sphere stress ball. Unique design with excellent grip and texture.",
                "price": 99,
                "original_price": 199,
                "category": "Stress Balls",
                "images": [base64_images[5]] if len(base64_images) > 5 else [],
                "stock": 80,
                "features": ["Unique design", "Good grip", "Portable", "Modern look"],
                "ratings": 4.4,
                "review_count": 0,
                "created_at": datetime.utcnow()
            },
            {
                "name": "Minimalist Leather Wallet",
                "description": "Sleek black leather wallet with multiple card slots. Compact, durable, and stylish.",
                "price": 249,
                "original_price": 499,
                "category": "Lifestyle",
                "images": [base64_images[6]] if len(base64_images) > 6 else [],
                "stock": 45,
                "features": ["Genuine leather", "Multiple slots", "Compact", "RFID protection"],
                "ratings": 4.5,
                "review_count": 0,
                "created_at": datetime.utcnow()
            },
            {
                "name": "Leather Key Pouch",
                "description": "Premium brown leather key pouch with keychain. Keep your keys organized and protected.",
                "price": 179,
                "original_price": 349,
                "category": "Lifestyle",
                "images": [base64_images[7]] if len(base64_images) > 7 else [],
                "stock": 55,
                "features": ["Genuine leather", "Keychain included", "Compact", "Durable"],
                "ratings": 4.2,
                "review_count": 0,
                "created_at": datetime.utcnow()
            }
        ]
        
        await db.products.insert_many(products)
        logger.info("Products created")
        
        # Create sample coupons
        coupons = [
            {
                "code": "WELCOME10",
                "discount_percent": 10,
                "min_order": 299,
                "max_discount": 100,
                "expires_at": datetime.utcnow() + timedelta(days=30),
                "usage_count": 0,
                "max_usage": 1000,
                "active": True
            },
            {
                "code": "STUDENT20",
                "discount_percent": 20,
                "min_order": 499,
                "max_discount": 200,
                "expires_at": datetime.utcnow() + timedelta(days=60),
                "usage_count": 0,
                "max_usage": 500,
                "active": True
            }
        ]
        
        await db.coupons.insert_many(coupons)
        logger.info("Coupons created")
        
        return {
            "success": True,
            "message": "Data seeded successfully",
            "products_created": len(products),
            "categories_created": len(categories),
            "coupons_created": len(coupons)
        }
    except Exception as e:
        logger.error(f"Error seeding data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to seed data: {str(e)}")

# ============== ROOT ENDPOINTS ==============

@api_router.get("/")
async def root():
    return {
        "message": "DuraGoods API",
        "version": "1.0",
        "status": "running"
    }

@api_router.get("/health")
async def health_check():
    return {"status": "healthy"}

# Include router
app.include_router(api_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shutdown event
@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
