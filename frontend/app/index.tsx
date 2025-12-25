import React, { useEffect } from 'react';
import { useRouter } from 'expo-router';
import { useAuthStore } from '../store/authStore';
import { Loading } from '../components/Loading';

export default function Index() {
  const router = useRouter();
  const { isAuthenticated, loading, loadUser } = useAuthStore();

  useEffect(() => {
    loadUser();
  }, []);

  useEffect(() => {
    if (!loading) {
      // Always go to tabs - guest mode enabled
      router.replace('/(tabs)');
    }
  }, [loading]);

  return <Loading message="Loading..." />;
}
