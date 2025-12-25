# 🛍️ DuraGoods - E-Commerce Mobile App

> **Affordable, Durable Chinese Products for Indian Students**

A complete full-stack mobile e-commerce application built with Expo, FastAPI, and MongoDB.

---

## 📱 Features

### 🔐 Authentication
- ✅ Email OTP Login (Dev Mode - OTP visible in alert)
- ✅ Guest Browsing Mode (No login required)
- ✅ Auto-fill OTP on verification screen
- ✅ Admin role support

### 🛒 Shopping Experience
- ✅ Product Catalog (8 seeded products)
- ✅ 3 Categories (Lighters, Stress Balls, Lifestyle)
- ✅ Product Search & Filter
- ✅ Product Detail Pages
- ✅ Shopping Cart (Zustand state management)
- ✅ Cart Badge with item count
- ✅ Wishlist Functionality

### 💳 Checkout & Payments
- ✅ Complete Checkout Flow
- ✅ COD (Cash on Delivery)
- ✅ Mock Payment for testing
- ✅ Coupon System (WELCOME10, STUDENT20)
- ✅ Address Management

### 📦 Order Management
- ✅ Order History
- ✅ Order Tracking with status updates
- ✅ Order Details View

### 👨‍💼 Admin Dashboard
- ✅ Product Management (CRUD)
- ✅ Order Management
- ✅ Analytics Dashboard
- ✅ Inventory Control

### ⭐ Additional Features
- ✅ Product Reviews & Ratings
- ✅ Social Sharing
- ✅ Pull-to-Refresh
- ✅ Loading States
- ✅ Error Handling

---

## 🏗️ Tech Stack

### Frontend
- **Framework:** Expo (React Native)
- **Language:** TypeScript
- **Navigation:** Expo Router (File-based routing)
- **State Management:** Zustand
- **Storage:** AsyncStorage
- **UI Components:** React Native core components
- **Icons:** @expo/vector-icons

### Backend
- **Framework:** FastAPI (Python)
- **Database:** MongoDB (Motor async driver)
- **Authentication:** Custom OTP system
- **Validation:** Pydantic

### Development
- **Package Manager:** Yarn (Frontend), pip (Backend)
- **Code Quality:** ESLint, Python linting
- **Version Control:** Git

---

## 📂 Project Structure

```
app/
├── backend/
│   ├── server.py           # FastAPI application
│   ├── requirements.txt    # Python dependencies
│   └── .env               # Backend environment variables
│
├── frontend/
│   ├── app/               # Expo Router screens
│   │   ├── (tabs)/       # Bottom tab navigation
│   │   │   ├── index.tsx       # Home screen
│   │   │   ├── categories.tsx  # Categories
│   │   │   ├── cart.tsx        # Shopping cart
│   │   │   ├── orders.tsx      # Order history
│   │   │   └── profile.tsx     # User profile
│   │   ├── product/
│   │   │   └── [id].tsx        # Product detail
│   │   ├── login.tsx           # Login screen
│   │   ├── verify-otp.tsx      # OTP verification
│   │   ├── checkout.tsx        # Checkout flow
│   │   └── _layout.tsx         # Root layout
│   │
│   ├── components/        # Reusable components
│   │   ├── ProductCard.tsx
│   │   ├── CartItem.tsx
│   │   ├── OrderCard.tsx
│   │   └── Loading.tsx
│   │
│   ├── services/          # API service layer
│   │   └── api.ts
│   │
│   ├── store/             # Zustand stores
│   │   ├── authStore.ts
│   │   └── cartStore.ts
│   │
│   ├── utils/             # Utilities
│   │   └── theme.ts
│   │
│   ├── package.json
│   └── .env              # Frontend environment variables
│
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites
- Node.js 18+
- Python 3.8+
- MongoDB
- Yarn
- Expo CLI

### Installation

1. **Clone the repository**
```bash
git clone <your-repo-url>
cd duragoods
```

2. **Install Backend Dependencies**
```bash
cd backend
pip install -r requirements.txt
```

3. **Install Frontend Dependencies**
```bash
cd frontend
yarn install
```

4. **Set up Environment Variables**

Backend (`.env`):
```env
MONGO_URL="mongodb://localhost:27017"
DB_NAME="duragoods_db"
SESSION_SECRET="your-secret-key-here"
ADMIN_EMAILS="admin@duragoods.com,founder@duragoods.com"
```

Frontend (`.env`):
```env
EXPO_PUBLIC_BACKEND_URL=http://localhost:8001
```

5. **Seed the Database**
```bash
# Start MongoDB
mongod

# Start backend
cd backend
uvicorn server:app --reload --port 8001

# In another terminal, seed data
curl -X POST http://localhost:8001/api/seed-data
```

6. **Start the Application**
```bash
# Terminal 1: Backend
cd backend
uvicorn server:app --reload --host 0.0.0.0 --port 8001

# Terminal 2: Frontend
cd frontend
expo start
```

---

## 🧪 Testing

### Test Credentials

**Regular User:**
- Any email address (e.g., user@example.com)
- OTP will be displayed in alert for testing

**Admin User:**
- admin@duragoods.com
- founder@duragoods.com

**Coupons:**
- `WELCOME10` - 10% off, min order ₹299
- `STUDENT20` - 20% off, min order ₹499

### API Testing
```bash
# Health check
curl http://localhost:8001/api/health

# Get products
curl http://localhost:8001/api/products

# Send OTP
curl -X POST http://localhost:8001/api/auth/send-otp \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com"}'
```

---

## 📊 Database Schema

### Collections

**users**
```json
{
  "_id": "ObjectId",
  "email": "string",
  "name": "string",
  "phone": "string",
  "addresses": [],
  "wishlist": [],
  "created_at": "datetime"
}
```

**products**
```json
{
  "_id": "ObjectId",
  "name": "string",
  "description": "string",
  "price": "float",
  "original_price": "float",
  "category": "string",
  "images": ["base64_string"],
  "stock": "int",
  "features": [],
  "ratings": "float",
  "review_count": "int"
}
```

**orders**
```json
{
  "_id": "ObjectId",
  "order_number": "string",
  "user_id": "string",
  "items": [],
  "total": "float",
  "payment_method": "string",
  "status": "string",
  "shipping_address": {},
  "tracking_updates": []
}
```

---

## 🔌 API Endpoints

### Authentication
- `POST /api/auth/send-otp` - Send OTP to email
- `POST /api/auth/verify-otp` - Verify OTP and login
- `GET /api/auth/me` - Get current user

### Products
- `GET /api/products` - List products (with filters)
- `GET /api/products/{id}` - Get product details
- `GET /api/categories` - List categories

### Cart
- `GET /api/cart` - Get user cart
- `POST /api/cart/add` - Add item to cart
- `PUT /api/cart/update` - Update cart item
- `DELETE /api/cart/remove` - Remove from cart

### Orders
- `POST /api/orders/create` - Create order
- `GET /api/orders` - Get user orders
- `GET /api/orders/{id}` - Get order details

### Wishlist
- `POST /api/wishlist/add` - Add to wishlist
- `GET /api/wishlist` - Get wishlist
- `DELETE /api/wishlist/remove` - Remove from wishlist

### Admin
- `POST /api/admin/products` - Create product
- `PUT /api/admin/products/{id}` - Update product
- `DELETE /api/admin/products/{id}` - Delete product
- `GET /api/admin/orders` - Get all orders
- `GET /api/admin/analytics` - Get analytics

---

## 🎯 Key Features Explained

### Guest Mode
Users can browse products without logging in. Authentication is only required for:
- Adding to cart
- Viewing cart
- Checkout
- Order history
- Profile management

### OTP Authentication (Dev Mode)
For MVP testing, OTP is displayed in:
1. Alert dialog on frontend
2. Backend logs
3. API response (remove in production)

### Cart State Management
- Local state: Zustand store (in-memory)
- Backend sync: MongoDB persistence
- Real-time badge updates
- Persists across navigation

### Optimized Queries
- Batch fetching for cart items (eliminated N+1)
- Aggregation pipeline for analytics
- Indexed queries for performance

---

## 📱 Mobile App Flow

```
1. Open App
   ↓
2. Guest Mode (Browse products)
   ↓
3. View Product Details
   ↓
4. Add to Cart (Login required)
   ↓
5. Login with Email OTP
   ↓
6. View Cart
   ↓
7. Checkout
   ↓
8. Order Confirmation
   ↓
9. Order Tracking
```

---

## 🐛 Debugging

### Console Logs
The app includes comprehensive logging:
```
[ADD TO CART] Starting - Product: Premium Zippo-Style Lighter
[ADD TO CART] User authenticated: 694dae4c...
[ZUSTAND CART] addItem called with: {...}
[ZUSTAND CART] New state: 1 items, total: 149
```

### Common Issues

**Issue:** OTP not received
**Solution:** Check backend logs or alert - OTP is shown for dev/testing

**Issue:** Cart not updating
**Solution:** Check console logs for cart state changes

**Issue:** Navigation not working
**Solution:** Ensure all routes are defined in `_layout.tsx`

---

## 🚢 Deployment

### Production Checklist
- [ ] Change `SESSION_SECRET` to strong random string
- [ ] Remove OTP from API response
- [ ] Set up real email service (SendGrid/AWS SES)
- [ ] Configure production MongoDB
- [ ] Set CORS origins to specific domains
- [ ] Add rate limiting
- [ ] Set up SSL/TLS
- [ ] Configure environment-specific .env files

### Deployment Platforms
- **Frontend:** Expo EAS Build → App Store/Play Store
- **Backend:** Railway, Render, AWS, DigitalOcean
- **Database:** MongoDB Atlas

---

## 🤝 Contributing

Contributions welcome! Please follow these steps:
1. Fork the repository
2. Create feature branch
3. Commit changes
4. Push to branch
5. Open pull request

---

## 📄 License

MIT License - See LICENSE file for details

---

## 👥 Team

Built by a student-founder team focused on bringing affordable, quality products to Indian students.

---

## 📞 Support

For issues and questions:
- Create an issue on GitHub
- Email: support@duragoods.com

---

## 🙏 Acknowledgments

- Expo team for the amazing framework
- FastAPI for the fast backend
- MongoDB for the flexible database
- All open-source contributors

---

**Happy Shopping! 🛍️**
