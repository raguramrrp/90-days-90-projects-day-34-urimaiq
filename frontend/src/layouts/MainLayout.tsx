import React, { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Bell,
  ChevronDown,
  ClipboardCheck,
  Compass,
  Globe,
  Headset,
  Home,
  LayoutGrid,
  LogOut,
  MapPin,
  Menu,
  Scale,
  Settings,
  ShieldCheck,
  User as UserIcon,
  X,
} from "lucide-react";
import { useApp } from "../contexts/AppContext";
import { getText } from "../translations/dictionary";
import { UrimaiqLogo } from "../components/SchemeIllustrations";

export const MainLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const {
    language,
    setLanguage,
    selectedState,
    setSelectedState,
    user,
    signOut,
    notifications,
    unreadCount,
    markNotificationRead,
    markAllNotificationsRead,
    compareIds,
  } = useApp();
  const t = getText(language);
  const navigate = useNavigate();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);

  const isAdminOrReviewer = Boolean(
    user?.roles.some((r) => r === "admin" || r === "reviewer")
  );

  const navItems = [
    { to: "/", label: t.nav.home, icon: Home, end: true },
    { to: "/discover", label: t.nav.discover, icon: Compass },
    { to: "/eligibility", label: t.nav.eligibility, icon: ClipboardCheck },
    {
      to: "/compare",
      label: compareIds.length > 0 ? `${t.nav.compare} (${compareIds.length})` : t.nav.compare,
      icon: Scale,
    },
    { to: "/my-benefits", label: t.nav.myBenefits, icon: ShieldCheck },
    { to: "/updates", label: t.nav.updates, icon: LayoutGrid },
    { to: "/support", label: t.nav.support, icon: Headset },
  ];

  const initials = user
    ? user.full_name
        .split(" ")
        .map((p) => p[0])
        .join("")
        .slice(0, 2)
        .toUpperCase()
    : "";

  return (
    <div className="min-h-screen flex flex-col bg-[#F5F8FC] text-[#17324F]">
      <header className="sticky top-0 z-40 bg-white border-b border-[#DFE8F2]">
        <div className="max-w-[1400px] mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
          {/* Brand */}
          <Link to="/" className="flex items-center gap-2 shrink-0">
            <UrimaiqLogo className="w-9 h-9" />
            <div className="leading-tight">
              <div className="text-base font-bold tracking-tight text-[#12345B]">
                {t.brandName}
              </div>
              <div className="text-[11px] text-[#63758A] hidden 2xl:block">
                {t.brandSubtitle}
              </div>
            </div>
          </Link>

          {/* Horizontal Top Navigation (Desktop) */}
          <nav aria-label="Primary Navigation" className="hidden lg:flex items-center gap-0.5 2xl:gap-1 min-w-0">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) =>
                    `inline-flex items-center gap-1 2xl:gap-1.5 px-2 2xl:px-2.5 py-1.5 rounded-lg text-xs 2xl:text-[13px] font-medium whitespace-nowrap transition-colors ${
                      isActive
                        ? "bg-[#12345B] text-white"
                        : "text-[#17324F] hover:bg-[#DCEEFF]/60"
                    }`
                  }
                >
                  <Icon className="w-3.5 h-3.5 shrink-0" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
            {isAdminOrReviewer && (
              <NavLink
                to="/admin"
                className={({ isActive }) =>
                  `inline-flex items-center gap-1 2xl:gap-1.5 px-2 2xl:px-2.5 py-1.5 rounded-lg text-xs 2xl:text-[13px] font-medium whitespace-nowrap transition-colors ${
                    isActive
                      ? "bg-[#159C8A] text-white"
                      : "text-[#159C8A] hover:bg-[#E8F7F3]"
                  }`
                }
              >
                <Settings className="w-3.5 h-3.5 shrink-0" />
                <span>{t.nav.admin}</span>
              </NavLink>
            )}
          </nav>

          {/* Right Controls */}
          <div className="flex items-center gap-1.5 xl:gap-2 shrink-0">
            {/* Language Toggle */}
            <button
              type="button"
              onClick={() => setLanguage(language === "en" ? "ta" : "en")}
              aria-label="Toggle language between Tamil and English"
              className="inline-flex items-center gap-1 px-2 xl:px-2.5 py-1.5 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC] hover:bg-[#DCEEFF]/50 text-xs font-medium text-[#12345B] whitespace-nowrap"
            >
              <Globe className="w-3.5 h-3.5 text-[#1768A5] shrink-0" />
              <span className="hidden xl:inline">
                {language === "en" ? "தமிழ் / EN" : "EN / தமிழ்"}
              </span>
              <span className="xl:hidden">{language === "en" ? "தமிழ்" : "EN"}</span>
            </button>

            {/* State Selector */}
            <div className="hidden xl:flex items-center gap-1 px-2.5 py-1 rounded-lg border border-[#DFE8F2] bg-[#F5F8FC]">
              <MapPin className="w-3.5 h-3.5 text-[#1768A5]" />
              <select
                aria-label="Select state applicability"
                value={selectedState}
                onChange={(e) => setSelectedState(e.target.value)}
                className="bg-transparent text-xs font-medium text-[#12345B] focus:outline-none cursor-pointer"
              >
                <option value="Tamil Nadu">{t.common.tamilNadu}</option>
                <option value="All India">{t.common.allIndia}</option>
              </select>
            </div>

            {/* Notification Centre */}
            <div className="relative">
              <button
                type="button"
                aria-label={t.common.notifications}
                onClick={() => {
                  setNotifOpen((o) => !o);
                  setProfileOpen(false);
                }}
                className="relative p-2 rounded-lg border border-[#DFE8F2] hover:bg-[#F5F8FC] text-[#17324F]"
              >
                <Bell className="w-4 h-4" />
                {unreadCount > 0 && (
                  <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-[#CE4D4D] text-white text-[10px] font-semibold flex items-center justify-center">
                    {unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 bg-white border border-[#DFE8F2] rounded-xl shadow-sm p-3 z-50">
                  <div className="flex items-center justify-between pb-2 border-b border-[#DFE8F2]">
                    <span className="text-sm font-semibold text-[#12345B]">
                      {t.common.notifications}
                    </span>
                    {unreadCount > 0 && (
                      <button
                        type="button"
                        onClick={() => void markAllNotificationsRead()}
                        className="text-xs text-[#1768A5] hover:underline"
                      >
                        {t.common.markAllRead}
                      </button>
                    )}
                  </div>
                  <div className="max-h-72 overflow-y-auto divide-y divide-[#DFE8F2] mt-1">
                    {notifications.length === 0 ? (
                      <p className="py-4 text-xs text-[#63758A] text-center">
                        {user ? t.common.noNotifications : "Sign in to view personalized alerts."}
                      </p>
                    ) : (
                      notifications.map((n) => (
                        <div
                          key={n.id}
                          className={`py-2.5 text-xs ${n.is_read ? "opacity-70" : "font-medium"}`}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <span className="text-[#12345B]">
                              {language === "ta" && n.title_ta ? n.title_ta : n.title_en}
                            </span>
                            {!n.is_read && (
                              <button
                                type="button"
                                onClick={() => void markNotificationRead(n.id)}
                                className="text-[11px] text-[#159C8A] shrink-0"
                              >
                                Read
                              </button>
                            )}
                          </div>
                          <p className="text-[#63758A] mt-0.5">
                            {language === "ta" && n.message_ta ? n.message_ta : n.message_en}
                          </p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* User Profile / Sign In */}
            {user ? (
              <div className="relative">
                <button
                  type="button"
                  onClick={() => {
                    setProfileOpen((o) => !o);
                    setNotifOpen(false);
                  }}
                  aria-label="User menu"
                  className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-full bg-[#DCEEFF] text-[#12345B] text-xs font-semibold"
                >
                  <span>{initials || "U"}</span>
                  <ChevronDown className="w-3.5 h-3.5" />
                </button>
                {profileOpen && (
                  <div className="absolute right-0 mt-2 w-56 bg-white border border-[#DFE8F2] rounded-xl shadow-sm p-2 z-50">
                    <div className="px-3 py-2 border-b border-[#DFE8F2]">
                      <div className="text-sm font-semibold text-[#12345B] truncate">
                        {user.full_name}
                      </div>
                      <div className="text-xs text-[#63758A] truncate">{user.email}</div>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        setProfileOpen(false);
                        navigate("/my-benefits?tab=privacy");
                      }}
                      className="w-full flex items-center gap-2 px-3 py-2 text-xs text-[#17324F] hover:bg-[#F5F8FC] rounded-lg mt-1"
                    >
                      <UserIcon className="w-3.5 h-3.5" />
                      <span>{t.auth.profile}</span>
                    </button>
                    {isAdminOrReviewer && (
                      <button
                        type="button"
                        onClick={() => {
                          setProfileOpen(false);
                          navigate("/admin");
                        }}
                        className="w-full flex items-center gap-2 px-3 py-2 text-xs text-[#159C8A] hover:bg-[#E8F7F3] rounded-lg"
                      >
                        <Settings className="w-3.5 h-3.5" />
                        <span>{t.nav.admin}</span>
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => {
                        setProfileOpen(false);
                        signOut();
                        navigate("/");
                      }}
                      className="w-full flex items-center gap-2 px-3 py-2 text-xs text-[#CE4D4D] hover:bg-red-50 rounded-lg"
                    >
                      <LogOut className="w-3.5 h-3.5" />
                      <span>{t.auth.signOut}</span>
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <Link
                to="/auth"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#12345B] text-white text-xs font-semibold hover:bg-[#1768A5] transition-colors"
              >
                <UserIcon className="w-3.5 h-3.5" />
                <span>{t.auth.signIn}</span>
              </Link>
            )}

            {/* Mobile Hamburger */}
            <button
              type="button"
              aria-label="Open navigation menu"
              onClick={() => setMobileOpen((o) => !o)}
              className="lg:hidden p-2 rounded-lg border border-[#DFE8F2] text-[#12345B]"
            >
              {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>

        {/* Mobile Compact Dropdown Navigation (NOT a persistent sidebar) */}
        {mobileOpen && (
          <div className="lg:hidden border-t border-[#DFE8F2] bg-white px-4 py-3 space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-medium ${
                      isActive ? "bg-[#12345B] text-white" : "text-[#17324F] hover:bg-[#F5F8FC]"
                    }`
                  }
                >
                  <Icon className="w-4 h-4" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
            {isAdminOrReviewer && (
              <NavLink
                to="/admin"
                onClick={() => setMobileOpen(false)}
                className="flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-medium text-[#159C8A] hover:bg-[#E8F7F3]"
              >
                <Settings className="w-4 h-4" />
                <span>{t.nav.admin}</span>
              </NavLink>
            )}
          </div>
        )}
      </header>

      <main className="flex-1 max-w-[1400px] w-full mx-auto px-4 sm:px-6 py-5">
        {children}
      </main>

      <footer className="bg-white border-t border-[#DFE8F2] mt-8">
        <div className="max-w-[1400px] mx-auto px-4 sm:px-6 py-5 flex flex-col md:flex-row items-start md:items-center justify-between gap-3 text-xs text-[#63758A]">
          <div>
            <span className="font-semibold text-[#12345B]">URIMAIQ</span> — {t.common.disclaimer}
          </div>
          <div className="flex flex-wrap items-center gap-4 shrink-0">
            <a
              href="https://www.tn.gov.in/"
              target="_blank"
              rel="noreferrer"
              className="hover:text-[#1768A5] underline"
            >
              tn.gov.in
            </a>
            <a
              href="https://www.myscheme.gov.in/"
              target="_blank"
              rel="noreferrer"
              className="hover:text-[#1768A5] underline"
            >
              myscheme.gov.in
            </a>
            <a
              href="https://www.india.gov.in/"
              target="_blank"
              rel="noreferrer"
              className="hover:text-[#1768A5] underline"
            >
              india.gov.in
            </a>
            <Link to="/support" className="hover:text-[#1768A5] underline">
              {t.nav.support}
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
};
