import React, { useEffect, useState } from 'react';
import { CloudSun, Wind, Droplets, Thermometer, CloudRain, AlertTriangle } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import api from '../services/api';
import { useLanguage } from '../contexts/LanguageContext';
import { Card, CardContent, CardHeader } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';

const DISTRICTS = ['Coimbatore', 'Thanjavur', 'Madurai', 'Erode', 'Salem', 'Chennai'];

export const WeatherIntelligencePage: React.FC = () => {
  const { lang } = useLanguage();
  const [district, setDistrict] = useState('Coimbatore');
  const [weather, setWeather] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api
      .get('/weather', { params: { district } })
      .then((res) => setWeather(res.data))
      .finally(() => setLoading(false));
  }, [district]);

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#166534]">
            {lang === 'ta' ? 'வானிலை முன்னறிவிப்பு' : 'Weather Intelligence'}
          </h1>
          <p className="text-sm text-[#6B7280]">
            {lang === 'ta'
              ? '7 நாள் வானிலை, மழை வாய்ப்பு மற்றும் விவசாய செயல்பாட்டு ஆலோசனைகள்'
              : '7-day forecast, rain probability, and farming activity suggestions'}
          </p>
        </div>

        <div className="flex items-center gap-3">
          {weather && (
            <Badge variant={weather.is_demo ? 'amber' : 'green'}>{weather.source}</Badge>
          )}
          <select
            value={district}
            onChange={(e) => setDistrict(e.target.value)}
            className="px-3.5 py-2 rounded-xl border border-emerald-200 bg-white text-sm font-semibold text-[#166534]"
          >
            {DISTRICTS.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading ? (
        <div className="h-48 bg-white rounded-2xl animate-pulse border border-emerald-100" />
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
            <Card>
              <CardContent className="p-4">
                <Thermometer className="w-5 h-5 text-amber-500 mb-2" />
                <p className="text-xs text-[#6B7280]">{lang === 'ta' ? 'வெப்பநிலை' : 'Temperature'}</p>
                <p className="text-xl font-extrabold">{weather.current.temperature}°C</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <Droplets className="w-5 h-5 text-sky-500 mb-2" />
                <p className="text-xs text-[#6B7280]">{lang === 'ta' ? 'ஈரப்பதம்' : 'Humidity'}</p>
                <p className="text-xl font-extrabold">{weather.current.humidity}%</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <Wind className="w-5 h-5 text-emerald-600 mb-2" />
                <p className="text-xs text-[#6B7280]">{lang === 'ta' ? 'காற்றின் வேகம்' : 'Wind Speed'}</p>
                <p className="text-xl font-extrabold">{weather.current.wind_speed} km/h</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <CloudRain className="w-5 h-5 text-blue-600 mb-2" />
                <p className="text-xs text-[#6B7280]">{lang === 'ta' ? 'மழை அளவு' : 'Rainfall'}</p>
                <p className="text-xl font-extrabold">{weather.current.rainfall} mm</p>
              </CardContent>
            </Card>
            <Card className="col-span-2 lg:col-span-1">
              <CardContent className="p-4">
                <CloudSun className="w-5 h-5 text-[#166534] mb-2" />
                <p className="text-xs text-[#6B7280]">{lang === 'ta' ? 'நிலை' : 'Condition'}</p>
                <p className="text-base font-extrabold">{weather.current.condition}</p>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Card className="lg:col-span-2">
              <CardHeader>
                <h2 className="text-base font-bold">
                  {lang === 'ta' ? '7 நாள் மழை வாய்ப்பு (%)' : '7-Day Rain Probability (%)'}
                </h2>
              </CardHeader>
              <CardContent className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={weather.forecast || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Bar dataKey="rain_prob" fill="#22C55E" radius={[6, 6, 0, 0]} name="Rain Probability (%)" />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <h2 className="text-base font-bold flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-500" />
                  {lang === 'ta' ? 'விவசாய ஆலோசனை' : 'Farming Suggestions'}
                </h2>
              </CardHeader>
              <CardContent className="space-y-3">
                {(weather.alerts || []).map((a: any, idx: number) => (
                  <div key={idx} className="p-3.5 rounded-xl bg-amber-50/70 border border-amber-200 space-y-1">
                    <p className="text-xs font-bold text-amber-900">
                      {lang === 'ta' ? a.title_ta : a.title_en}
                    </p>
                    <p className="text-xs text-amber-800">
                      {lang === 'ta' ? a.message_ta : a.message_en}
                    </p>
                  </div>
                ))}
                <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-100 text-xs text-[#166534]">
                  {lang === 'ta'
                    ? 'காலை 6–9 மணிக்குள் மருந்து தெளித்தல் மற்றும் உரமிடுதல் சிறந்தது.'
                    : 'Best window for spraying & foliar feeding: 6:00 AM – 9:00 AM when wind speed is low.'}
                </div>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <h2 className="text-base font-bold">
                {lang === 'ta' ? '7 நாள் விரிவான முன்னறிவிப்பு' : '7-Day Detailed Forecast'}
              </h2>
            </CardHeader>
            <CardContent className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
              {(weather.forecast || []).map((day: any) => (
                <div key={day.date} className="p-3 rounded-xl bg-[#F8FAF7] border border-emerald-100 text-center space-y-1">
                  <p className="text-xs font-bold text-[#166534]">{day.date}</p>
                  <p className="text-sm font-extrabold text-[#1F2937]">
                    {day.temp_max}° / {day.temp_min}°
                  </p>
                  <p className="text-xs text-sky-700 font-semibold">{day.rain_prob}% rain</p>
                  <p className="text-[11px] text-[#6B7280]">{day.rain_mm} mm</p>
                </div>
              ))}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
};
