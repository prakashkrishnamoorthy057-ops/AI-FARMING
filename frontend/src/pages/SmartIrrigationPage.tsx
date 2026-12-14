import React, { useEffect, useState } from 'react';
import { Droplets, AlertCircle, Clock, CloudRain } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import api from '../services/api';
import { useLanguage } from '../contexts/LanguageContext';
import { Card, CardContent, CardHeader } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';

export const SmartIrrigationPage: React.FC = () => {
  const { lang } = useLanguage();
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    api.get('/irrigation').then((res) => setData(res.data));
  }, []);

  if (!data) {
    return <div className="h-48 bg-white rounded-2xl animate-pulse border border-emerald-100" />;
  }

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#166534]">
            {lang === 'ta' ? 'ஸ்மார்ட் பாசன மேலாண்மை' : 'Smart Irrigation'}
          </h1>
          <p className="text-sm text-[#6B7280]">
            {lang === 'ta'
              ? 'வானிலை மற்றும் பயிர் நிலைக்கு ஏற்ப நீர் பாய்ச்சல் வழிகாட்டுதல்'
              : 'Weather-aware irrigation guidance and weekly water usage tracking'}
          </p>
        </div>
        <Badge variant={data.sensor_connected ? 'green' : 'amber'}>
          {data.sensor_connected ? 'IoT Sensor Live' : 'No Physical Sensor Connected'}
        </Badge>
      </div>

      {!data.sensor_connected && (
        <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 flex items-start gap-3 text-sm text-amber-900">
          <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
          <div>
            <p className="font-bold">Soil Moisture Sensor Not Connected</p>
            <p className="text-xs mt-0.5">{data.soil_moisture_note}</p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-5">
            <p className="text-xs font-semibold text-[#6B7280]">{lang === 'ta' ? 'பயிர் வகை' : 'Crop Type'}</p>
            <p className="text-base font-extrabold text-[#1F2937] mt-1">{data.crop_type}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-5">
            <p className="text-xs font-semibold text-[#6B7280]">{lang === 'ta' ? 'மண் ஈரப்பதம்' : 'Soil Moisture'}</p>
            <p className="text-base font-extrabold text-[#1F2937] mt-1">
              {data.soil_moisture_percent !== null ? `${data.soil_moisture_percent}%` : 'Sensor N/A'}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-5">
            <p className="text-xs font-semibold text-[#6B7280] flex items-center gap-1">
              <Clock className="w-3.5 h-3.5" /> {lang === 'ta' ? 'கடைசி பாசனம்' : 'Last Irrigation'}
            </p>
            <p className="text-sm font-bold text-[#1F2937] mt-1">{data.last_irrigation}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-5">
            <p className="text-xs font-semibold text-[#6B7280] flex items-center gap-1">
              <CloudRain className="w-3.5 h-3.5 text-sky-600" /> {lang === 'ta' ? 'பரிந்துரை' : 'Suggested Status'}
            </p>
            <p className="text-sm font-bold text-[#166534] mt-1">
              {lang === 'ta' ? data.suggested_status_ta : data.suggested_status_en}
            </p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="flex items-center justify-between">
          <h2 className="text-base font-bold flex items-center gap-2">
            <Droplets className="w-4 h-4 text-sky-600" />
            {lang === 'ta' ? 'வாராந்திர நீர் பயன்பாடு (லிட்டர் - மாதிரி)' : 'Weekly Water Usage (Liters - Demo)'}
          </h2>
          <Badge variant="amber">Sample History</Badge>
        </CardHeader>
        <CardContent className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data.weekly_water_liters || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
              <XAxis dataKey="day" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="liters" fill="#0284C7" radius={[6, 6, 0, 0]} name="Water (Liters)" />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>
    </div>
  );
};
