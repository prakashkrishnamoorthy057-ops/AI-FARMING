import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  MapPin,
  Calendar,
  Thermometer,
  Droplets,
  CloudRain,
  Sprout,
  Store,
  AlertTriangle,
  ScanLine,
  ArrowRight,
  Package,
  IndianRupee,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  LineChart,
  Line,
  BarChart,
  Bar,
  Legend,
} from 'recharts';
import api from '../services/api';
import { useAuth } from '../contexts/AuthContext';
import { useLanguage } from '../contexts/LanguageContext';
import { Card, CardContent, CardHeader } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';

export const DashboardOverview: React.FC = () => {
  const { user, farm } = useAuth();
  const { lang } = useLanguage();
  const [data, setData] = useState<any>(null);
  const [weather, setWeather] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get('/dashboard/overview')
      .then((res) => {
        setData(res.data);
        const dist = res.data?.farm?.district || 'Coimbatore';
        return api.get('/weather', { params: { district: dist } }).catch(() => null);
      })
      .then((wRes) => {
        if (wRes) setWeather(wRes.data);
      })
      .finally(() => setLoading(false));
  }, [user]);

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="h-32 bg-white rounded-2xl animate-pulse border border-emerald-100" />
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 bg-white rounded-2xl animate-pulse border border-emerald-100" />
          ))}
        </div>
      </div>
    );
  }

  const activeFarm = farm || data?.farm;
  const todayStr = new Date().toLocaleDateString(lang === 'ta' ? 'ta-IN' : 'en-IN', {
    weekday: 'long',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });

  return (
    <div className="space-y-6 animate-fade-in-up">
      {/* Welcome Banner + Prominent Velaan Market CTA */}
      <div className="bg-[#166534] text-white rounded-3xl p-6 sm:p-8 shadow-md flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
        <div className="space-y-2">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 text-xs font-semibold text-[#A3E635]">
            <Calendar className="w-3.5 h-3.5" />
            <span>{todayStr}</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold">
            {lang === 'ta'
              ? `வணக்கம், ${user ? user.name : 'விவசாயி'}!`
              : `Welcome back, ${user ? user.name : 'Farmer'}!`}
          </h1>
          <p className="text-sm text-emerald-100 flex flex-wrap items-center gap-4">
            <span className="inline-flex items-center gap-1.5">
              <MapPin className="w-4 h-4 text-[#A3E635]" />
              {activeFarm
                ? `${activeFarm.farm_name} • ${activeFarm.location}, ${activeFarm.district}`
                : lang === 'ta'
                ? 'பண்ணை விவரம் அமைக்கப்படவில்லை'
                : 'No farm profile configured yet'}
            </span>
            {activeFarm && (
              <span className="text-emerald-200 text-xs">
                {activeFarm.land_size_acres} Acres • {activeFarm.soil_type} (pH {activeFarm.soil_ph})
              </span>
            )}
          </p>
        </div>

        <Link to="/velaan-market" className="shrink-0">
          <Button size="lg" variant="secondary" className="w-full sm:w-auto shadow-lg">
            <Store className="w-5 h-5" />
            <span>
              {lang === 'ta'
                ? 'வேளாண் மார்க்கெட்டுக்குச் செல்ல / Visit Velaan Market'
                : 'Visit Velaan Market / வேளாண் மார்க்கெட்டுக்குச் செல்ல'}
            </span>
            <ArrowRight className="w-4 h-4" />
          </Button>
        </Link>
      </div>

      {/* Weather & Farm KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-5 flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold text-[#6B7280]">
                {lang === 'ta' ? 'வெப்பநிலை' : 'Temperature'}
              </p>
              <p className="text-2xl font-extrabold text-[#1F2937] mt-1">
                {weather?.current?.temperature != null ? `${weather.current.temperature}°C` : 'N/A'}
              </p>
              <p className="text-xs text-[#22C55E] font-medium mt-0.5">
                {weather?.current?.condition || 'Live weather unavailable'}
              </p>
            </div>
            <div className="w-11 h-11 rounded-2xl bg-amber-50 text-amber-600 flex items-center justify-center">
              <Thermometer className="w-6 h-6" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5 flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold text-[#6B7280]">
                {lang === 'ta' ? 'ஈரப்பதம் & மழை' : 'Humidity & Rainfall'}
              </p>
              <p className="text-2xl font-extrabold text-[#1F2937] mt-1">
                {weather?.current?.humidity != null
                  ? `${weather.current.humidity}% • ${weather.current.rainfall ?? 0}mm`
                  : 'N/A'}
              </p>
              <p className="text-xs text-[#6B7280] mt-0.5">
                {weather?.source || (lang === 'ta' ? 'நேரடி வானிலை' : 'Weather feed')}
              </p>
            </div>
            <div className="w-11 h-11 rounded-2xl bg-sky-50 text-sky-600 flex items-center justify-center">
              <CloudRain className="w-6 h-6" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5 flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold text-[#6B7280]">
                {lang === 'ta' ? 'பண்ணை நிலை' : 'Farm Status'}
              </p>
              <p className="text-2xl font-extrabold text-[#166534] mt-1">
                {activeFarm ? `${activeFarm.land_size_acres} Acres` : 'Not Set'}
              </p>
              <p className="text-xs text-[#22C55E] font-medium mt-0.5">
                {activeFarm ? activeFarm.soil_type : 'Log in & set up farm'}
              </p>
            </div>
            <div className="w-11 h-11 rounded-2xl bg-emerald-50 text-[#166534] flex items-center justify-center">
              <Sprout className="w-6 h-6" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5 flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold text-[#6B7280]">
                {lang === 'ta' ? 'வேளாண் விற்பனை' : 'Velaan Sales & Listings'}
              </p>
              <p className="text-2xl font-extrabold text-[#1F2937] mt-1">
                ₹{data?.stats?.total_revenue ?? 0}
              </p>
              <p className="text-xs text-[#6B7280] mt-0.5">
                {data?.stats?.total_products ?? 0} {lang === 'ta' ? 'பொருட்கள்' : 'Active Products'}
              </p>
            </div>
            <div className="w-11 h-11 rounded-2xl bg-lime-100 text-[#166534] flex items-center justify-center">
              <IndianRupee className="w-6 h-6" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-[#1F2937]">
                {lang === 'ta' ? 'வாராந்திர வானிலை போக்கு' : '7-Day Weather Trend'}
              </h2>
              <p className="text-xs text-[#6B7280]">Temperature (°C) & Humidity (%)</p>
            </div>
            <Badge variant="amber">Demo Telemetry</Badge>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data?.weather_trend || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="day" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Area type="monotone" dataKey="temp" stroke="#166534" fill="#22C55E" fillOpacity={0.2} name="Temp (°C)" />
                <Area type="monotone" dataKey="humidity" stroke="#0284C7" fill="#38BDF8" fillOpacity={0.15} name="Humidity (%)" />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-[#1F2937]">
                {lang === 'ta' ? 'பயிர் ஆரோக்கிய குறியீடு' : 'Crop Health Score Trend'}
              </h2>
              <p className="text-xs text-[#6B7280]">Tomato, Paddy & Turmeric</p>
            </div>
            <Badge variant="amber">Demo Index</Badge>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data?.crop_health_trend || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="week" tick={{ fontSize: 12 }} />
                <YAxis domain={[70, 100]} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="tomato" stroke="#EF4444" strokeWidth={2} name="Tomato" />
                <Line type="monotone" dataKey="paddy" stroke="#166534" strokeWidth={2} name="Paddy" />
                <Line type="monotone" dataKey="turmeric" stroke="#D97706" strokeWidth={2} name="Turmeric" />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Market Price Comparison + Alerts & Disease History */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <CardHeader className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-[#1F2937]">
                {lang === 'ta'
                  ? 'வேளாண் மார்க்கெட் vs மண்டி விலை ஒப்பீடு (₹/kg)'
                  : 'Velaan Direct vs Mandi Price Comparison (₹/kg)'}
              </h2>
            </div>
            <Link to="/market-prices" className="text-xs font-bold text-[#166534] hover:underline">
              {lang === 'ta' ? 'முழு விலை பட்டியல் →' : 'Full Market Prices →'}
            </Link>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.market_comparison || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="crop" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="velaan_price" fill="#166534" radius={[6, 6, 0, 0]} name="Velaan Direct (₹/kg)" />
                <Bar dataKey="mandi_avg" fill="#A3E635" radius={[6, 6, 0, 0]} name="Mandi Avg (₹/kg)" />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <div className="space-y-4">
          <Card>
            <CardHeader>
              <h2 className="text-sm font-bold text-[#1F2937] flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-500" />
                {lang === 'ta' ? 'அறிவிப்புகள் & எச்சரிக்கைகள்' : 'Alerts & Notifications'}
              </h2>
            </CardHeader>
            <CardContent className="p-4 space-y-3">
              {(data?.notifications || []).map((n: any) => (
                <div key={n.id} className="p-3 rounded-xl bg-[#F8FAF7] border border-emerald-100">
                  <p className="text-xs font-bold text-[#166534]">
                    {lang === 'ta' ? n.title_ta : n.title_en}
                  </p>
                  <p className="text-xs text-[#6B7280] mt-1">
                    {lang === 'ta' ? n.message_ta : n.message_en}
                  </p>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-[#1F2937] flex items-center gap-2">
                <ScanLine className="w-4 h-4 text-[#166534]" />
                {lang === 'ta' ? 'சமீபத்திய நோய் ஆய்வுகள்' : 'Recent Disease Scans'}
              </h2>
              <Link to="/disease-detection" className="text-xs font-semibold text-[#166534]">
                Scan
              </Link>
            </CardHeader>
            <CardContent className="p-4 space-y-2">
              {(data?.recent_scans || []).slice(0, 2).map((s: any) => (
                <div key={s.id} className="p-2.5 rounded-xl bg-emerald-50/50 border border-emerald-100">
                  <p className="text-xs font-bold text-[#1F2937]">{s.crop_name}</p>
                  <p className="text-xs text-[#166534]">{s.predicted_disease}</p>
                  <p className="text-[11px] text-[#6B7280]">Confidence: {s.confidence}%</p>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Quick Action Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Link to="/my-products" className="p-4 rounded-2xl bg-white border border-emerald-100 hover:border-[#22C55E] flex items-center gap-3 shadow-sm">
          <Package className="w-8 h-8 text-[#166534]" />
          <div>
            <p className="text-sm font-bold">{lang === 'ta' ? 'புதிய விளைபொருள் சேர்க்க' : 'Add Farm Product'}</p>
            <p className="text-xs text-[#6B7280]">{lang === 'ta' ? 'வேளாண் மார்க்கெட்டில் விற்க' : 'List directly on Velaan Market'}</p>
          </div>
        </Link>
        <Link to="/smart-irrigation" className="p-4 rounded-2xl bg-white border border-emerald-100 hover:border-[#22C55E] flex items-center gap-3 shadow-sm">
          <Droplets className="w-8 h-8 text-sky-600" />
          <div>
            <p className="text-sm font-bold">{lang === 'ta' ? 'பாசன ஆலோசனை' : 'Irrigation Advisory'}</p>
            <p className="text-xs text-[#6B7280]">{lang === 'ta' ? 'நீர் பயன்பாடு & அட்டவணை' : 'Check water schedule'}</p>
          </div>
        </Link>
        <Link to="/ai-assistant" className="p-4 rounded-2xl bg-white border border-emerald-100 hover:border-[#22C55E] flex items-center gap-3 shadow-sm">
          <Sprout className="w-8 h-8 text-[#22C55E]" />
          <div>
            <p className="text-sm font-bold">{lang === 'ta' ? 'AI விவசாய ஆலோசகர்' : 'Ask AI Assistant'}</p>
            <p className="text-xs text-[#6B7280]">{lang === 'ta' ? 'தமிழில் கேள்வி கேளுங்கள்' : 'Get bilingual agronomy help'}</p>
          </div>
        </Link>
      </div>
    </div>
  );
};
