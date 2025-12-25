import { create } from 'zustand';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { User } from '../services/api';

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isAdmin: boolean;
  loading: boolean;
  login: (user: User, isAdmin: boolean) => Promise<void>;
  logout: () => Promise<void>;
  loadUser: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: false,
  isAdmin: false,
  loading: true,
  
  login: async (user: User, isAdmin: boolean) => {
    await AsyncStorage.setItem('user', JSON.stringify(user));
    await AsyncStorage.setItem('isAdmin', JSON.stringify(isAdmin));
    set({ user, isAuthenticated: true, isAdmin, loading: false });
  },
  
  logout: async () => {
    await AsyncStorage.removeItem('user');
    await AsyncStorage.removeItem('isAdmin');
    set({ user: null, isAuthenticated: false, isAdmin: false, loading: false });
  },
  
  loadUser: async () => {
    try {
      const userStr = await AsyncStorage.getItem('user');
      const isAdminStr = await AsyncStorage.getItem('isAdmin');
      
      if (userStr) {
        const user = JSON.parse(userStr);
        const isAdmin = isAdminStr ? JSON.parse(isAdminStr) : false;
        set({ user, isAuthenticated: true, isAdmin, loading: false });
      } else {
        set({ loading: false });
      }
    } catch (error) {
      console.error('Error loading user:', error);
      set({ loading: false });
    }
  },
}));
