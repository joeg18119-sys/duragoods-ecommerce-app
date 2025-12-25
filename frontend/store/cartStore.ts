import { create } from 'zustand';
import { CartItem } from '../services/api';

interface CartState {
  items: CartItem[];
  totalItems: number;
  totalPrice: number;
  setCart: (items: CartItem[]) => void;
  addItem: (item: CartItem) => void;
  updateItem: (productId: string, quantity: number) => void;
  removeItem: (productId: string) => void;
  clearCart: () => void;
}

export const useCartStore = create<CartState>((set) => ({
  items: [],
  totalItems: 0,
  totalPrice: 0,
  
  setCart: (items: CartItem[]) => {
    const totalItems = items.reduce((sum, item) => sum + item.quantity, 0);
    const totalPrice = items.reduce((sum, item) => sum + (item.price * item.quantity), 0);
    set({ items, totalItems, totalPrice });
  },
  
  addItem: (item: CartItem) => {
    console.log('[ZUSTAND CART] addItem called with:', item);
    set((state) => {
      console.log('[ZUSTAND CART] Current state:', state.items.length, 'items');
      const existingItem = state.items.find(i => i.product_id === item.product_id);
      let newItems;
      
      if (existingItem) {
        console.log('[ZUSTAND CART] Item exists, updating quantity');
        newItems = state.items.map(i => 
          i.product_id === item.product_id 
            ? { ...i, quantity: i.quantity + item.quantity }
            : i
        );
      } else {
        console.log('[ZUSTAND CART] New item, adding to cart');
        newItems = [...state.items, item];
      }
      
      const totalItems = newItems.reduce((sum, i) => sum + i.quantity, 0);
      const totalPrice = newItems.reduce((sum, i) => sum + (i.price * i.quantity), 0);
      
      console.log('[ZUSTAND CART] New state:', newItems.length, 'items, total:', totalPrice);
      
      return { items: newItems, totalItems, totalPrice };
    });
  },
  
  updateItem: (productId: string, quantity: number) => {
    set((state) => {
      const newItems = quantity > 0
        ? state.items.map(i => i.product_id === productId ? { ...i, quantity } : i)
        : state.items.filter(i => i.product_id !== productId);
      
      const totalItems = newItems.reduce((sum, i) => sum + i.quantity, 0);
      const totalPrice = newItems.reduce((sum, i) => sum + (i.price * i.quantity), 0);
      
      return { items: newItems, totalItems, totalPrice };
    });
  },
  
  removeItem: (productId: string) => {
    set((state) => {
      const newItems = state.items.filter(i => i.product_id !== productId);
      const totalItems = newItems.reduce((sum, i) => sum + i.quantity, 0);
      const totalPrice = newItems.reduce((sum, i) => sum + (i.price * i.quantity), 0);
      
      return { items: newItems, totalItems, totalPrice };
    });
  },
  
  clearCart: () => {
    set({ items: [], totalItems: 0, totalPrice: 0 });
  },
}));
