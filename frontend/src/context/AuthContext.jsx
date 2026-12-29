import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, setTokens } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('cc_user') || 'null');
    } catch {
      return null;
    }
  });
  const [savedItems, setSavedItems] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('cc_saved_cache') || '[]');
    } catch {
      return [];
    }
  });
  const [notifications, setNotifications] = useState({ unread_count: 0, results: [] });
  const [toast, setToast] = useState(null);
  const [loadingAuth, setLoadingAuth] = useState(true);

  const showToast = useCallback((message) => {
    setToast(message);
    setTimeout(() => setToast((cur) => (cur === message ? null : cur)), 3600);
  }, []);

  const persistUser = (u) => {
    setUser(u);
    if (u) localStorage.setItem('cc_user', JSON.stringify(u));
    else localStorage.removeItem('cc_user');
  };

  const syncSavedAndNotifications = useCallback(async () => {
    const tokens = JSON.parse(localStorage.getItem('cc_tokens') || 'null');
    if (!tokens?.access) return;
    try {
      const [saved, notif] = await Promise.all([
        api.get('/saved/'),
        api.get('/community/notifications/'),
      ]);
      setSavedItems(saved || []);
      localStorage.setItem('cc_saved_cache', JSON.stringify(saved || []));
      setNotifications(notif || { unread_count: 0, results: [] });
    } catch {
      // Ignore offline errors so cached savedItems remain available
    }
  }, []);

  const refreshProfile = useCallback(async () => {
    const tokens = JSON.parse(localStorage.getItem('cc_tokens') || 'null');
    if (!tokens?.access) {
      setLoadingAuth(false);
      return;
    }
    try {
      const me = await api.get('/auth/me/');
      persistUser(me);
      await syncSavedAndNotifications();
    } catch {
      setTokens(null);
      persistUser(null);
    } finally {
      setLoadingAuth(false);
    }
  }, [syncSavedAndNotifications]);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  const login = async (username, password) => {
    const res = await api.post('/auth/login/', { username, password }, { auth: false });
    setTokens({ access: res.access, refresh: res.refresh });
    persistUser(res.user);
    await syncSavedAndNotifications();
    showToast(`Welcome back, ${res.user.display_name || res.user.username}!`);
    return res.user;
  };

  const register = async (payload) => {
    const res = await api.post('/auth/register/', payload, { auth: false });
    setTokens({ access: res.access, refresh: res.refresh });
    persistUser(res.user);
    await syncSavedAndNotifications();
    showToast('Welcome to CUCEK Campus Connect!');
    return res.user;
  };

  const googleLogin = async (payload) => {
    const res = await api.post('/auth/google/', payload, { auth: false });
    setTokens({ access: res.access, refresh: res.refresh });
    persistUser(res.user);
    await syncSavedAndNotifications();
    showToast(`Signed in with Google (${res.user.email})`);
    return res.user;
  };

  const logout = async () => {
    try {
      await api.post('/auth/logout/', {});
    } catch {
      // Continue client signout even if token already expired
    }
    setTokens(null);
    persistUser(null);
    setSavedItems([]);
    localStorage.removeItem('cc_saved_cache');
    setNotifications({ unread_count: 0, results: [] });
    showToast('Signed out.');
  };

  const isSaved = (itemType, itemId) =>
    savedItems.some((s) => s.item_type === itemType && Number(s.item_id) === Number(itemId));

  const toggleSave = async (itemType, itemId) => {
    if (!user) {
      showToast('Please sign in to save items.');
      return false;
    }
    if (isSaved(itemType, itemId)) {
      await api.del('/saved/', { item_type: itemType, item_id: itemId });
      showToast('Removed from Saved Hub');
    } else {
      await api.post('/saved/', { item_type: itemType, item_id: itemId });
      showToast('Saved to your CUCEK Hub');
    }
    await syncSavedAndNotifications();
    return true;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        setUser: persistUser,
        savedItems,
        notifications,
        loadingAuth,
        toast,
        showToast,
        login,
        register,
        googleLogin,
        logout,
        refreshProfile,
        syncSavedAndNotifications,
        isSaved,
        toggleSave,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
