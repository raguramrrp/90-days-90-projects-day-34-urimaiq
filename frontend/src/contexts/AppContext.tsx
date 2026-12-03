import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, getStoredToken, setStoredToken } from "../services/api";
import { Language, User } from "../types";

interface NotificationItem {
  id: number;
  notification_type: string;
  title_en: string;
  title_ta: string;
  message_en: string;
  message_ta: string;
  scheme_id: number | null;
  is_read: boolean;
  created_at: string;
}

interface AppContextValue {
  language: Language;
  setLanguage: (lang: Language) => void;
  selectedState: string;
  setSelectedState: (st: string) => void;
  user: User | null;
  authLoading: boolean;
  setAuthSession: (token: string, user: User) => void;
  signOut: () => void;
  refreshUser: () => Promise<void>;
  compareIds: number[];
  toggleCompareId: (id: number) => void;
  clearCompareIds: () => void;
  savedSchemeIds: Set<number>;
  toggleSaveScheme: (schemeId: number) => Promise<void>;
  notifications: NotificationItem[];
  unreadCount: number;
  refreshNotifications: () => Promise<void>;
  markNotificationRead: (id: number) => Promise<void>;
  markAllNotificationsRead: () => Promise<void>;
}

const AppContext = createContext<AppContextValue | undefined>(undefined);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [language, setLangState] = useState<Language>(
    () => (localStorage.getItem("urimaiq_lang") as Language) || "en"
  );
  const [selectedState, setSelectedState] = useState<string>("Tamil Nadu");
  const [user, setUser] = useState<User | null>(null);
  const [authLoading, setAuthLoading] = useState<boolean>(Boolean(getStoredToken()));
  const [compareIds, setCompareIds] = useState<number[]>(() => {
    try {
      const raw = localStorage.getItem("urimaiq_compare_ids");
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  });
  const [savedSchemeIds, setSavedSchemeIds] = useState<Set<number>>(new Set());
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState<number>(0);

  const setLanguage = (lang: Language) => {
    setLangState(lang);
    localStorage.setItem("urimaiq_lang", lang);
  };

  const refreshNotifications = useCallback(async () => {
    if (!getStoredToken()) {
      setNotifications([]);
      setUnreadCount(0);
      return;
    }
    try {
      const res = await api.get<{ unread_count: number; items: NotificationItem[] }>(
        "/citizen/notifications"
      );
      setNotifications(res.items);
      setUnreadCount(res.unread_count);
    } catch {
      // ignore if unauthorized
    }
  }, []);

  const refreshSavedSchemes = useCallback(async () => {
    if (!getStoredToken()) {
      setSavedSchemeIds(new Set());
      return;
    }
    try {
      const saved = await api.get<{ id: number }[]>("/citizen/saved-schemes");
      setSavedSchemeIds(new Set(saved.map((s) => s.id)));
    } catch {
      setSavedSchemeIds(new Set());
    }
  }, []);

  const refreshUser = useCallback(async () => {
    if (!getStoredToken()) {
      setUser(null);
      setAuthLoading(false);
      return;
    }
    try {
      const me = await api.me();
      setUser(me);
      await Promise.all([refreshSavedSchemes(), refreshNotifications()]);
    } catch {
      setStoredToken(null);
      setUser(null);
    } finally {
      setAuthLoading(false);
    }
  }, [refreshNotifications, refreshSavedSchemes]);

  useEffect(() => {
    void refreshUser();
  }, [refreshUser]);

  const setAuthSession = (token: string, nextUser: User) => {
    setStoredToken(token);
    setUser(nextUser);
    void refreshSavedSchemes();
    void refreshNotifications();
  };

  const signOut = () => {
    if (getStoredToken()) {
      void api.post("/auth/logout").catch(() => {});
    }
    setStoredToken(null);
    setUser(null);
    setSavedSchemeIds(new Set());
    setNotifications([]);
    setUnreadCount(0);
  };

  const toggleCompareId = (id: number) => {
    setCompareIds((prev) => {
      let next: number[];
      if (prev.includes(id)) {
        next = prev.filter((x) => x !== id);
      } else if (prev.length >= 3) {
        next = [...prev.slice(1), id];
      } else {
        next = [...prev, id];
      }
      localStorage.setItem("urimaiq_compare_ids", JSON.stringify(next));
      return next;
    });
  };

  const clearCompareIds = () => {
    setCompareIds([]);
    localStorage.setItem("urimaiq_compare_ids", "[]");
  };

  const toggleSaveScheme = async (schemeId: number) => {
    if (!user) {
      throw new Error("Please sign in to save schemes.");
    }
    if (savedSchemeIds.has(schemeId)) {
      await api.del(`/citizen/saved-schemes/${schemeId}`);
      setSavedSchemeIds((prev) => {
        const next = new Set(prev);
        next.delete(schemeId);
        return next;
      });
    } else {
      await api.post(`/citizen/saved-schemes/${schemeId}`);
      setSavedSchemeIds((prev) => new Set(prev).add(schemeId));
    }
  };

  const markNotificationRead = async (id: number) => {
    await api.patch(`/citizen/notifications/${id}/read`);
    await refreshNotifications();
  };

  const markAllNotificationsRead = async () => {
    await api.post("/citizen/notifications/read-all");
    await refreshNotifications();
  };

  return (
    <AppContext.Provider
      value={{
        language,
        setLanguage,
        selectedState,
        setSelectedState,
        user,
        authLoading,
        setAuthSession,
        signOut,
        refreshUser,
        compareIds,
        toggleCompareId,
        clearCompareIds,
        savedSchemeIds,
        toggleSaveScheme,
        notifications,
        unreadCount,
        refreshNotifications,
        markNotificationRead,
        markAllNotificationsRead,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}
