#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for DuraGoods E-commerce Platform
Tests all backend endpoints including auth, products, cart, orders, wishlist, reviews, coupons, and admin APIs
"""

import requests
import json
import time
import sys
from datetime import datetime

# Base URL from frontend environment
BASE_URL = "https://durabuy.preview.emergentagent.com/api"

class DuraGoodsAPITester:
    def __init__(self):
        self.base_url = BASE_URL
        self.session = requests.Session()
        self.user_id = None
        self.user_email = "test.user@duragoods.com"
        self.admin_email = "admin@duragoods.com"
        self.test_otp = None
        self.product_ids = []
        self.order_id = None
        self.test_results = {
            "passed": 0,
            "failed": 0,
            "errors": []
        }
    
    def log_result(self, test_name, success, message="", response_data=None):
        """Log test results"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
        if message:
            print(f"   {message}")
        if not success and response_data:
            print(f"   Response: {response_data}")
        
        if success:
            self.test_results["passed"] += 1
        else:
            self.test_results["failed"] += 1
            self.test_results["errors"].append(f"{test_name}: {message}")
        print()
    
    def make_request(self, method, endpoint, **kwargs):
        """Make HTTP request with error handling"""
        url = f"{self.base_url}{endpoint}"
        try:
            response = self.session.request(method, url, timeout=60, **kwargs)
            return response
        except requests.exceptions.RequestException as e:
            print(f"Request error for {method} {endpoint}: {e}")
            return None
    
    def test_health_check(self):
        """Test basic API health"""
        print("🔍 Testing API Health Check...")
        
        response = self.make_request("GET", "/health")
        if response and response.status_code == 200:
            self.log_result("API Health Check", True, "API is responding")
        else:
            self.log_result("API Health Check", False, f"API not responding: {response.status_code if response else 'No response'}")
    
    def test_authentication_flow(self):
        """Test complete authentication flow"""
        print("🔐 Testing Authentication Flow...")
        
        # Test 1: Send OTP
        otp_data = {"email": self.user_email}
        response = self.make_request("POST", "/auth/send-otp", json=otp_data)
        
        if response and response.status_code == 200:
            data = response.json()
            if data.get("success") and "otp" in data:
                self.test_otp = data["otp"]
                self.log_result("Send OTP", True, f"OTP sent successfully: {self.test_otp}")
            else:
                self.log_result("Send OTP", False, "OTP not returned in response", data)
                return
        else:
            self.log_result("Send OTP", False, f"Failed to send OTP: {response.status_code if response else 'No response'}")
            return
        
        # Test 2: Verify OTP with wrong code
        wrong_otp_data = {"email": self.user_email, "otp": "000000"}
        response = self.make_request("POST", "/auth/verify-otp", json=wrong_otp_data)
        
        if response and response.status_code == 400:
            self.log_result("Verify Wrong OTP", True, "Correctly rejected wrong OTP")
        else:
            self.log_result("Verify Wrong OTP", False, f"Should have rejected wrong OTP, got status: {response.status_code if response else 'No response'}")
        
        # Test 3: Verify OTP with correct code
        verify_data = {"email": self.user_email, "otp": self.test_otp}
        response = self.make_request("POST", "/auth/verify-otp", json=verify_data)
        
        if response and response.status_code == 200:
            data = response.json()
            if data.get("success") and "user" in data:
                self.user_id = data["user"]["_id"]
                self.log_result("Verify Correct OTP", True, f"User authenticated: {self.user_id}")
            else:
                self.log_result("Verify Correct OTP", False, "User data not returned", data)
        else:
            self.log_result("Verify Correct OTP", False, f"Failed to verify OTP: {response.status_code if response else 'No response'}")
        
        # Test 4: Get current user
        if self.user_id:
            response = self.make_request("GET", f"/auth/me?email={self.user_email}")
            if response and response.status_code == 200:
                data = response.json()
                if "user" in data:
                    self.log_result("Get Current User", True, "User details retrieved")
                else:
                    self.log_result("Get Current User", False, "User details not found", data)
            else:
                self.log_result("Get Current User", False, f"Failed to get user: {response.status_code if response else 'No response'}")
    
    def test_product_apis(self):
        """Test product-related APIs"""
        print("🛍️ Testing Product APIs...")
        
        # Test 1: Get all products
        response = self.make_request("GET", "/products")
        if response and response.status_code == 200:
            data = response.json()
            if "products" in data and len(data["products"]) >= 8:
                self.product_ids = [p["_id"] for p in data["products"]]
                self.log_result("Get All Products", True, f"Retrieved {len(data['products'])} products")
            else:
                self.log_result("Get All Products", False, f"Expected 8+ products, got {len(data.get('products', []))}", data)
        else:
            self.log_result("Get All Products", False, f"Failed to get products: {response.status_code if response else 'No response'}")
        
        # Test 2: Filter by category
        response = self.make_request("GET", "/products?category=Lighters")
        if response and response.status_code == 200:
            data = response.json()
            if "products" in data:
                lighter_products = [p for p in data["products"] if p["category"] == "Lighters"]
                self.log_result("Filter by Category", True, f"Found {len(lighter_products)} lighter products")
            else:
                self.log_result("Filter by Category", False, "No products in response", data)
        else:
            self.log_result("Filter by Category", False, f"Failed to filter products: {response.status_code if response else 'No response'}")
        
        # Test 3: Search products
        response = self.make_request("GET", "/products?search=zippo")
        if response and response.status_code == 200:
            data = response.json()
            if "products" in data:
                self.log_result("Search Products", True, f"Search returned {len(data['products'])} products")
            else:
                self.log_result("Search Products", False, "No products in search response", data)
        else:
            self.log_result("Search Products", False, f"Failed to search products: {response.status_code if response else 'No response'}")
        
        # Test 4: Get single product with reviews
        if self.product_ids:
            product_id = self.product_ids[0]
            response = self.make_request("GET", f"/products/{product_id}")
            if response and response.status_code == 200:
                data = response.json()
                if "product" in data and "reviews" in data:
                    self.log_result("Get Single Product", True, "Product details with reviews retrieved")
                else:
                    self.log_result("Get Single Product", False, "Product or reviews missing", data)
            else:
                self.log_result("Get Single Product", False, f"Failed to get product: {response.status_code if response else 'No response'}")
        
        # Test 5: Get categories
        response = self.make_request("GET", "/categories")
        if response and response.status_code == 200:
            data = response.json()
            if "categories" in data and len(data["categories"]) >= 3:
                self.log_result("Get Categories", True, f"Retrieved {len(data['categories'])} categories")
            else:
                self.log_result("Get Categories", False, f"Expected 3+ categories, got {len(data.get('categories', []))}", data)
        else:
            self.log_result("Get Categories", False, f"Failed to get categories: {response.status_code if response else 'No response'}")
    
    def test_cart_apis(self):
        """Test cart management APIs"""
        print("🛒 Testing Cart APIs...")
        
        if not self.user_id or not self.product_ids:
            self.log_result("Cart Tests", False, "Missing user_id or product_ids for cart testing")
            return
        
        # Test 1: Get empty cart
        response = self.make_request("GET", f"/cart?user_id={self.user_id}")
        if response and response.status_code == 200:
            data = response.json()
            if "cart" in data:
                self.log_result("Get Empty Cart", True, "Empty cart retrieved")
            else:
                self.log_result("Get Empty Cart", False, "Cart data missing", data)
        else:
            self.log_result("Get Empty Cart", False, f"Failed to get cart: {response.status_code if response else 'No response'}")
        
        # Test 2: Add item to cart
        add_data = {"product_id": self.product_ids[0], "quantity": 2}
        response = self.make_request("POST", f"/cart/add?user_id={self.user_id}", json=add_data)
        if response and response.status_code == 200:
            data = response.json()
            if data.get("success"):
                self.log_result("Add to Cart", True, "Item added to cart")
            else:
                self.log_result("Add to Cart", False, "Add to cart failed", data)
        else:
            self.log_result("Add to Cart", False, f"Failed to add to cart: {response.status_code if response else 'No response'}")
        
        # Test 3: Get cart with items
        response = self.make_request("GET", f"/cart?user_id={self.user_id}")
        if response and response.status_code == 200:
            data = response.json()
            if "cart" in data and len(data["cart"].get("items", [])) > 0:
                self.log_result("Get Cart with Items", True, f"Cart has {len(data['cart']['items'])} items")
            else:
                self.log_result("Get Cart with Items", False, "Cart should have items", data)
        else:
            self.log_result("Get Cart with Items", False, f"Failed to get cart: {response.status_code if response else 'No response'}")
        
        # Test 4: Update cart quantity
        update_data = {"product_id": self.product_ids[0], "quantity": 3}
        response = self.make_request("PUT", f"/cart/update?user_id={self.user_id}", json=update_data)
        if response and response.status_code == 200:
            data = response.json()
            if data.get("success"):
                self.log_result("Update Cart Quantity", True, "Cart quantity updated")
            else:
                self.log_result("Update Cart Quantity", False, "Update cart failed", data)
        else:
            self.log_result("Update Cart Quantity", False, f"Failed to update cart: {response.status_code if response else 'No response'}")
        
        # Test 5: Remove item from cart
        response = self.make_request("DELETE", f"/cart/remove?product_id={self.product_ids[0]}&user_id={self.user_id}")
        if response and response.status_code == 200:
            data = response.json()
            if data.get("success"):
                self.log_result("Remove from Cart", True, "Item removed from cart")
            else:
                self.log_result("Remove from Cart", False, "Remove from cart failed", data)
        else:
            self.log_result("Remove from Cart", False, f"Failed to remove from cart: {response.status_code if response else 'No response'}")
    
    def test_order_apis(self):
        """Test order management APIs"""
        print("📦 Testing Order APIs...")
        
        if not self.user_id or not self.product_ids:
            self.log_result("Order Tests", False, "Missing user_id or product_ids for order testing")
            return
        
        # First add item to cart for order creation
        add_data = {"product_id": self.product_ids[0], "quantity": 1}
        self.make_request("POST", f"/cart/add?user_id={self.user_id}", json=add_data)
        
        # Test 1: Create order with COD
        order_data = {
            "items": [{
                "product_id": self.product_ids[0],
                "product_name": "Test Product",
                "quantity": 1,
                "price": 149,
                "image": ""
            }],
            "total": 149,
            "payment_method": "COD",
            "shipping_address": {
                "name": "Test User",
                "phone": "9876543210",
                "address": "123 Test Street",
                "city": "Mumbai",
                "state": "Maharashtra",
                "pincode": "400001"
            }
        }
        
        response = self.make_request("POST", f"/orders/create?user_id={self.user_id}", json=order_data)
        if response and response.status_code == 200:
            data = response.json()
            if data.get("success") and "order" in data:
                self.order_id = data["order"]["_id"]
                self.log_result("Create COD Order", True, f"Order created: {data['order']['order_number']}")
            else:
                self.log_result("Create COD Order", False, "Order creation failed", data)
        else:
            self.log_result("Create COD Order", False, f"Failed to create order: {response.status_code if response else 'No response'}")
        
        # Test 2: Create order with MOCK payment
        order_data["payment_method"] = "MOCK"
        response = self.make_request("POST", f"/orders/create?user_id={self.user_id}", json=order_data)
        if response and response.status_code == 200:
            data = response.json()
            if data.get("success"):
                self.log_result("Create MOCK Payment Order", True, "MOCK payment order created")
            else:
                self.log_result("Create MOCK Payment Order", False, "MOCK order creation failed", data)
        else:
            self.log_result("Create MOCK Payment Order", False, f"Failed to create MOCK order: {response.status_code if response else 'No response'}")
        
        # Test 3: Get user orders
        response = self.make_request("GET", f"/orders?user_id={self.user_id}")
        if response and response.status_code == 200:
            data = response.json()
            if "orders" in data and len(data["orders"]) > 0:
                self.log_result("Get User Orders", True, f"Retrieved {len(data['orders'])} orders")
            else:
                self.log_result("Get User Orders", False, "No orders found", data)
        else:
            self.log_result("Get User Orders", False, f"Failed to get orders: {response.status_code if response else 'No response'}")
        
        # Test 4: Get single order
        if self.order_id:
            response = self.make_request("GET", f"/orders/{self.order_id}?user_id={self.user_id}")
            if response and response.status_code == 200:
                data = response.json()
                if "order" in data:
                    self.log_result("Get Single Order", True, "Order details retrieved")
                else:
                    self.log_result("Get Single Order", False, "Order details missing", data)
            else:
                self.log_result("Get Single Order", False, f"Failed to get order: {response.status_code if response else 'No response'}")
    
    def test_wishlist_apis(self):
        """Test wishlist APIs"""
        print("❤️ Testing Wishlist APIs...")
        
        if not self.user_id or not self.product_ids:
            self.log_result("Wishlist Tests", False, "Missing user_id or product_ids for wishlist testing")
            return
        
        # Test 1: Add to wishlist
        response = self.make_request("POST", f"/wishlist/add?product_id={self.product_ids[0]}&user_id={self.user_id}")
        if response and response.status_code == 200:
            data = response.json()
            if data.get("success"):
                self.log_result("Add to Wishlist", True, "Product added to wishlist")
            else:
                self.log_result("Add to Wishlist", False, "Add to wishlist failed", data)
        else:
            self.log_result("Add to Wishlist", False, f"Failed to add to wishlist: {response.status_code if response else 'No response'}")
        
        # Test 2: Get wishlist
        response = self.make_request("GET", f"/wishlist?user_id={self.user_id}")
        if response and response.status_code == 200:
            data = response.json()
            if "products" in data:
                self.log_result("Get Wishlist", True, f"Wishlist has {len(data['products'])} products")
            else:
                self.log_result("Get Wishlist", False, "Wishlist data missing", data)
        else:
            self.log_result("Get Wishlist", False, f"Failed to get wishlist: {response.status_code if response else 'No response'}")
        
        # Test 3: Remove from wishlist
        response = self.make_request("DELETE", f"/wishlist/remove?product_id={self.product_ids[0]}&user_id={self.user_id}")
        if response and response.status_code == 200:
            data = response.json()
            if data.get("success"):
                self.log_result("Remove from Wishlist", True, "Product removed from wishlist")
            else:
                self.log_result("Remove from Wishlist", False, "Remove from wishlist failed", data)
        else:
            self.log_result("Remove from Wishlist", False, f"Failed to remove from wishlist: {response.status_code if response else 'No response'}")
    
    def test_review_apis(self):
        """Test review APIs"""
        print("⭐ Testing Review APIs...")
        
        if not self.user_id or not self.product_ids:
            self.log_result("Review Tests", False, "Missing user_id or product_ids for review testing")
            return
        
        # Test 1: Add review
        review_data = {
            "product_id": self.product_ids[0],
            "rating": 5,
            "comment": "Excellent product! Very satisfied with the quality and delivery."
        }
        
        response = self.make_request("POST", f"/reviews?user_id={self.user_id}", json=review_data)
        if response and response.status_code == 200:
            data = response.json()
            if data.get("success"):
                self.log_result("Add Review", True, "Review added successfully")
            else:
                self.log_result("Add Review", False, "Add review failed", data)
        else:
            self.log_result("Add Review", False, f"Failed to add review: {response.status_code if response else 'No response'}")
        
        # Test 2: Verify product rating updated
        response = self.make_request("GET", f"/products/{self.product_ids[0]}")
        if response and response.status_code == 200:
            data = response.json()
            if "product" in data and data["product"].get("review_count", 0) > 0:
                self.log_result("Product Rating Updated", True, f"Product now has {data['product']['review_count']} reviews")
            else:
                self.log_result("Product Rating Updated", False, "Product rating not updated", data)
        else:
            self.log_result("Product Rating Updated", False, f"Failed to verify rating update: {response.status_code if response else 'No response'}")
    
    def test_coupon_apis(self):
        """Test coupon validation APIs"""
        print("🎫 Testing Coupon APIs...")
        
        # Test 1: Valid WELCOME10 coupon
        response = self.make_request("POST", "/coupons/validate?code=WELCOME10&total=300")
        if response and response.status_code == 200:
            data = response.json()
            if data.get("valid") and data.get("discount") == 30:  # 10% of 300
                self.log_result("WELCOME10 Coupon", True, f"Discount applied: ₹{data['discount']}")
            else:
                self.log_result("WELCOME10 Coupon", False, "Incorrect discount calculation", data)
        else:
            self.log_result("WELCOME10 Coupon", False, f"Failed to validate WELCOME10: {response.status_code if response else 'No response'}")
        
        # Test 2: Valid STUDENT20 coupon
        response = self.make_request("POST", "/coupons/validate?code=STUDENT20&total=500")
        if response and response.status_code == 200:
            data = response.json()
            if data.get("valid") and data.get("discount") == 100:  # 20% of 500
                self.log_result("STUDENT20 Coupon", True, f"Discount applied: ₹{data['discount']}")
            else:
                self.log_result("STUDENT20 Coupon", False, "Incorrect discount calculation", data)
        else:
            self.log_result("STUDENT20 Coupon", False, f"Failed to validate STUDENT20: {response.status_code if response else 'No response'}")
        
        # Test 3: Invalid coupon
        response = self.make_request("POST", "/coupons/validate?code=INVALID&total=500")
        if response and response.status_code == 404:
            self.log_result("Invalid Coupon", True, "Correctly rejected invalid coupon")
        else:
            self.log_result("Invalid Coupon", False, f"Should have rejected invalid coupon, got status: {response.status_code if response else 'No response'}")
        
        # Test 4: Coupon with insufficient order amount
        response = self.make_request("POST", "/coupons/validate?code=WELCOME10&total=200")
        if response and response.status_code == 400:
            self.log_result("Insufficient Order Amount", True, "Correctly rejected due to minimum order amount")
        else:
            self.log_result("Insufficient Order Amount", False, f"Should have rejected due to minimum order amount, got status: {response.status_code if response else 'No response'}")
    
    def test_admin_apis(self):
        """Test admin APIs"""
        print("👑 Testing Admin APIs...")
        
        # Test 1: Admin analytics
        response = self.make_request("GET", f"/admin/analytics?admin_email={self.admin_email}")
        if response and response.status_code == 200:
            data = response.json()
            if all(key in data for key in ["total_users", "total_products", "total_orders", "total_revenue"]):
                self.log_result("Admin Analytics", True, f"Analytics: {data['total_users']} users, {data['total_products']} products")
            else:
                self.log_result("Admin Analytics", False, "Analytics data incomplete", data)
        else:
            self.log_result("Admin Analytics", False, f"Failed to get analytics: {response.status_code if response else 'No response'}")
        
        # Test 2: Get all orders (admin)
        response = self.make_request("GET", f"/admin/orders?admin_email={self.admin_email}")
        if response and response.status_code == 200:
            data = response.json()
            if "orders" in data:
                self.log_result("Admin Get Orders", True, f"Retrieved {len(data['orders'])} orders")
            else:
                self.log_result("Admin Get Orders", False, "Orders data missing", data)
        else:
            self.log_result("Admin Get Orders", False, f"Failed to get orders: {response.status_code if response else 'No response'}")
        
        # Test 3: Update order status
        if self.order_id:
            status_data = {"status": "confirmed", "tracking_message": "Order confirmed and being processed"}
            response = self.make_request("PUT", f"/admin/orders/{self.order_id}/status?admin_email={self.admin_email}", json=status_data)
            if response and response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    self.log_result("Update Order Status", True, "Order status updated")
                else:
                    self.log_result("Update Order Status", False, "Status update failed", data)
            else:
                self.log_result("Update Order Status", False, f"Failed to update status: {response.status_code if response else 'No response'}")
        
        # Test 4: Create new product (admin)
        product_data = {
            "name": "Test Admin Product",
            "description": "Product created via admin API for testing",
            "price": 99,
            "original_price": 199,
            "category": "Lifestyle",
            "images": ["data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAYEBQYFBAYGBQYHBwYIChAKCgkJChQODwwQFxQYGBcUFhYaHSUfGhsjHBYWICwgIyYnKSopGR8tMC0oMCUoKSj/2wBDAQcHBwoIChMKChMoGhYaKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCj/wAARCAABAAEDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAv/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFQEBAQAAAAAAAAAAAAAAAAAAAAX/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwCdABmX/9k="],
            "stock": 10,
            "features": ["Test feature 1", "Test feature 2"]
        }
        
        response = self.make_request("POST", f"/admin/products?admin_email={self.admin_email}", json=product_data)
        if response and response.status_code == 200:
            data = response.json()
            if data.get("success") and "product" in data:
                new_product_id = data["product"]["_id"]
                self.log_result("Create Product", True, f"Product created: {new_product_id}")
                
                # Test 5: Update product
                update_data = product_data.copy()
                update_data["price"] = 89
                response = self.make_request("PUT", f"/admin/products/{new_product_id}?admin_email={self.admin_email}", json=update_data)
                if response and response.status_code == 200:
                    self.log_result("Update Product", True, "Product updated successfully")
                else:
                    self.log_result("Update Product", False, f"Failed to update product: {response.status_code if response else 'No response'}")
                
                # Test 6: Delete product
                response = self.make_request("DELETE", f"/admin/products/{new_product_id}?admin_email={self.admin_email}")
                if response and response.status_code == 200:
                    self.log_result("Delete Product", True, "Product deleted successfully")
                else:
                    self.log_result("Delete Product", False, f"Failed to delete product: {response.status_code if response else 'No response'}")
            else:
                self.log_result("Create Product", False, "Product creation failed", data)
        else:
            self.log_result("Create Product", False, f"Failed to create product: {response.status_code if response else 'No response'}")
        
        # Test 7: Non-admin access (should fail)
        response = self.make_request("GET", f"/admin/analytics?admin_email=notadmin@test.com")
        if response and response.status_code == 403:
            self.log_result("Non-Admin Access Denied", True, "Correctly denied non-admin access")
        else:
            self.log_result("Non-Admin Access Denied", False, f"Should have denied non-admin access, got status: {response.status_code if response else 'No response'}")
    
    def run_all_tests(self):
        """Run all test suites"""
        print("🚀 Starting DuraGoods Backend API Testing")
        print(f"Base URL: {self.base_url}")
        print("=" * 60)
        
        # Run test suites in order
        self.test_health_check()
        self.test_authentication_flow()
        self.test_product_apis()
        self.test_cart_apis()
        self.test_order_apis()
        self.test_wishlist_apis()
        self.test_review_apis()
        self.test_coupon_apis()
        self.test_admin_apis()
        
        # Print summary
        print("=" * 60)
        print("🏁 TEST SUMMARY")
        print(f"✅ Passed: {self.test_results['passed']}")
        print(f"❌ Failed: {self.test_results['failed']}")
        print(f"📊 Success Rate: {(self.test_results['passed'] / (self.test_results['passed'] + self.test_results['failed']) * 100):.1f}%")
        
        if self.test_results['errors']:
            print("\n❌ FAILED TESTS:")
            for error in self.test_results['errors']:
                print(f"   • {error}")
        
        return self.test_results['failed'] == 0

if __name__ == "__main__":
    tester = DuraGoodsAPITester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)