import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate, Link } from 'react-router-dom';
import {
  LayoutDashboard,
  ScanLine,
  CloudSun,
  Sprout,
  Droplets,
  TrendingUp,
  Bot,
  Store,
  Package,
  ClipboardList,
  Settings,
  LogOut,
  Menu,
  X,
  Globe,
  Leaf,
  LogIn,
} from 'lucide-react';
import { useLanguage } from '../contexts/LanguageContext';
import { useAuth } from '../contexts/AuthContext';
import { t } from '../utils/translations';

export const DashboardLayout: React.FC = () => {
  const { lang, toggleLang } = useLanguage();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const dict = t(lang);

  const navItems = [
    { to: '/dashboard', label: dict.nav.overview, icon: LayoutDashboard, end: true },
    { to: '/disease-detection', label: dict.nav.disease, icon: ScanLine },
    { to: '/weather', label: dict.nav.weather, icon: CloudSun },
    { to: '/crop-recommendation', label: dict.nav.cropRec, icon: Sprout },
    { to: '/smart-irrigation', label: dict.nav.irrigation, icon: Droplets },
    { to: '/market-prices', label: dict.nav.marketPrices, icon: TrendingUp },
    { to: '/ai-assistant', label: dict.nav.chatbot, icon: Bot },
    { to: '/velaan-market', label: dict.nav.market, icon: Store },
    { to: '/my-products', label: dict.nav.myProducts, icon: Package },
    { to: '/my-orders', label: dict.nav.myOrders, icon: ClipboardList },
    { to: '/settings', label: dict.nav.settings, icon: Settings },
  ];

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <div className="min-h-screen bg-[#F8FAF7] flex">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/40 z-30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:sticky top-0 left-0 z-40 h-screen w-72 bg-white border-r border-emerald-100 flex flex-col transition-transform duration-200 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="p-5 border-b border-emerald-100 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-10 h-10 rounded-xl bg-[#166534] flex items-center justify-center text-white shadow-sm">
              <Leaf className="w-5 h-5 text-[#A3E635]" />
            </div>
            <div>
              <p className="text-sm font-bold text-[#166534] leading-tight">{dict.brandName}</p>
              <p className="text-xs font-medium text-[#22C55E]">{dict.brandSub}</p>
            </div>
          </Link>
          <button
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-1.5 rounded-lg text-gray-500 hover:bg-gray-100"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto p-3 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-semibold transition-colors ${
                    isActive
                      ? 'bg-[#166534] text-white shadow-sm'
                      : 'text-[#1F2937] hover:bg-emerald-50 hover:text-[#166534]'
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-3 border-t border-emerald-100 space-y-2">
          {user ? (
            <button
              onClick={handleLogout}
              className="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-semibold text-red-600 hover:bg-red-50 transition-colors cursor-pointer"
            >
              <LogOut className="w-4 h-4" />
              <span>{dict.nav.logout}</span>
            </button>
          ) : (
            <Link
              to="/login"
              className="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-semibold text-[#166534] bg-emerald-50 hover:bg-emerald-100 transition-colors"
            >
              <LogIn className="w-4 h-4" />
              <span>{dict.nav.login}</span>
            </Link>
          )}
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 bg-white/90 backdrop-blur border-b border-emerald-100 px-4 sm:px-6 py-3 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-xl border border-emerald-100 text-[#166534] hover:bg-emerald-50"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="hidden sm:block">
              <p className="text-xs font-medium text-[#6B7280]">{dict.tagline}</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={toggleLang}
              className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border border-emerald-200 bg-emerald-50/70 hover:bg-emerald-100 text-xs font-bold text-[#166534] cursor-pointer transition-colors"
            >
              <Globe className="w-3.5 h-3.5" />
              {lang === 'ta' ? 'தமிழ் / EN' : 'English / த'}
            </button>

            {user ? (
              <div className="flex items-center gap-2.5 pl-2 border-l border-gray-200">
                <div className="w-8 h-8 rounded-full bg-[#166534] text-white flex items-center justify-center text-xs font-bold">
                  {user.name.charAt(0).toUpperCase()}
                </div>
                <div className="hidden md:block text-left">
                  <p className="text-xs font-bold text-[#1F2937] leading-tight">{user.name}</p>
                  <p className="text-[11px] text-[#22C55E] font-semibold capitalize">{user.role}</p>
                </div>
              </div>
            ) : (
              <Link
                to="/login"
                className="px-3.5 py-1.5 rounded-xl bg-[#166534] text-white text-xs font-semibold hover:bg-[#14532d]"
              >
                {dict.nav.login}
              </Link>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
