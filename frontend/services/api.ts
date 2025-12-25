import axios from 'axios';
import Constants from 'expo-constants';

const EXPO_PUBLIC_BACKEND_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL;

if (!EXPO_PUBLIC_BACKEND_URL) {
  throw new Error('EXPO_PUBLIC_BACKEND_URL must be set in environment variables');
}

const api = axios.create({
  baseURL: `${EXPO_PUBLIC_BACKEND_URL}/api`,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export interface User {
  _id: string;
  email: string;
  name?: string;
  phone?: string;
  addresses?: any[];
  wishlist?: string[];
}

export interface Product {
  _id: string;
  name: string;
  description: string;
  price: number;
  original_price?: number;
  category: string;
  images: string[];
  stock: number;
  features: string[];
  ratings: number;
  review_count: number;
}

export interface Category {
  _id: string;
  name: string;
  description: string;
  image: string;
  product_count: number;
}

export interface CartItem {
  product_id: string;
  quantity: number;
  price: number;
  product?: Product;
}

export interface Order {
  _id: string;
  order_number: string;
  user_id: string;
  items: any[];
  total: number;
  discount: number;
  final_total: number;
  payment_method: string;
  payment_status: string;
  status: string;
  shipping_address: any;
  tracking_updates: any[];
  created_at: string;
}

// Auth
export const sendOTP = async (email: string) => {
  const response = await api.post('/auth/send-otp', { email });
  return response.data;
};

export const verifyOTP = async (email: string, otp: string) => {
  const response = await api.post('/auth/verify-otp', { email, otp });
  return response.data;
};

export const getCurrentUser = async (email: string) => {
  const response = await api.get('/auth/me', { params: { email } });
  return response.data;
};

// Products
export const getProducts = async (category?: string, search?: string) => {
  const response = await api.get('/products', { params: { category, search } });
  return response.data;
};

export const getProduct = async (id: string) => {
  const response = await api.get(`/products/${id}`);
  return response.data;
};

export const getCategories = async () => {
  const response = await api.get('/categories');
  return response.data;
};

// Cart
export const getCart = async (userId: string) => {
  const response = await api.get('/cart', { params: { user_id: userId } });
  return response.data;
};

export const addToCart = async (userId: string, productId: string, quantity: number = 1) => {
  const response = await api.post('/cart/add', 
    { product_id: productId, quantity },
    { params: { user_id: userId } }
  );
  return response.data;
};

export const updateCart = async (userId: string, productId: string, quantity: number) => {
  const response = await api.put('/cart/update',
    { product_id: productId, quantity },
    { params: { user_id: userId } }
  );
  return response.data;
};

export const removeFromCart = async (userId: string, productId: string) => {
  const response = await api.delete('/cart/remove', {
    params: { user_id: userId, product_id: productId }
  });
  return response.data;
};

// Orders
export const createOrder = async (userId: string, orderData: any) => {
  const response = await api.post('/orders/create', orderData, {
    params: { user_id: userId }
  });
  return response.data;
};

export const getOrders = async (userId: string) => {
  const response = await api.get('/orders', { params: { user_id: userId } });
  return response.data;
};

export const getOrder = async (userId: string, orderId: string) => {
  const response = await api.get(`/orders/${orderId}`, {
    params: { user_id: userId }
  });
  return response.data;
};

// Wishlist
export const getWishlist = async (userId: string) => {
  const response = await api.get('/wishlist', { params: { user_id: userId } });
  return response.data;
};

export const addToWishlist = async (userId: string, productId: string) => {
  const response = await api.post('/wishlist/add', null, {
    params: { user_id: userId, product_id: productId }
  });
  return response.data;
};

export const removeFromWishlist = async (userId: string, productId: string) => {
  const response = await api.delete('/wishlist/remove', {
    params: { user_id: userId, product_id: productId }
  });
  return response.data;
};

// Reviews
export const addReview = async (userId: string, productId: string, rating: number, comment: string) => {
  const response = await api.post('/reviews',
    { product_id: productId, rating, comment },
    { params: { user_id: userId } }
  );
  return response.data;
};

// Coupons
export const validateCoupon = async (code: string, total: number) => {
  const response = await api.post('/coupons/validate', null, {
    params: { code, total }
  });
  return response.data;
};

// Admin
export const createProduct = async (adminEmail: string, productData: any) => {
  const response = await api.post('/admin/products', productData, {
    params: { admin_email: adminEmail }
  });
  return response.data;
};

export const updateProduct = async (adminEmail: string, productId: string, productData: any) => {
  const response = await api.put(`/admin/products/${productId}`, productData, {
    params: { admin_email: adminEmail }
  });
  return response.data;
};

export const deleteProduct = async (adminEmail: string, productId: string) => {
  const response = await api.delete(`/admin/products/${productId}`, {
    params: { admin_email: adminEmail }
  });
  return response.data;
};

export const getAllOrders = async (adminEmail: string) => {
  const response = await api.get('/admin/orders', {
    params: { admin_email: adminEmail }
  });
  return response.data;
};

export const updateOrderStatus = async (adminEmail: string, orderId: string, status: string, trackingMessage?: string) => {
  const response = await api.put(`/admin/orders/${orderId}/status`,
    { status, tracking_message: trackingMessage },
    { params: { admin_email: adminEmail } }
  );
  return response.data;
};

export const getAnalytics = async (adminEmail: string) => {
  const response = await api.get('/admin/analytics', {
    params: { admin_email: adminEmail }
  });
  return response.data;
};

export default api;
