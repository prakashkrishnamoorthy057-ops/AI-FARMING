import React, { useState } from 'react';
import { Sprout, CheckCircle2 } from 'lucide-react';
import api from '../services/api';
import { useLanguage } from '../contexts/LanguageContext';
import { Card, CardContent, CardHeader } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';

export const CropRecommendationPage: React.FC = () => {
  const { lang } = useLanguage();
  const [form, setForm] = useState({
    location: 'Coimbatore, Tamil Nadu',
    soil_type: 'Red Loam',
    soil_ph: 6.7,
    season: 'Kharif',
    water_availability: 'Moderate',
    land_size: 4.5,
    rainfall_mm: 850,
  });
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post('/crop-recommendation', form);
      setResults(res.data.recommendations || []);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#166534]">
            {lang === 'ta' ? 'AI பயிர் பரிந்துரை' : 'AI Crop Recommendation'}
          </h1>
          <p className="text-sm text-[#6B7280]">
            {lang === 'ta'
              ? 'உங்கள் மண் மற்றும் நீர் நிலைக்கு ஏற்ற சிறந்த பயிர்களைக் கண்டறியுங்கள்.'
              : 'Enter soil, water, and season details to get tailored crop suggestions.'}
          </p>
        </div>
        <Badge variant="lime">Agronomic Rule Engine</Badge>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-1">
          <CardHeader>
            <h2 className="text-base font-bold">
              {lang === 'ta' ? 'பண்ணை விவரங்கள்' : 'Farm Parameters'}
            </h2>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold mb-1">Location / இடம்</label>
                <input
                  value={form.location}
                  onChange={(e) => setForm({ ...form, location: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Soil Type / மண் வகை</label>
                <select
                  value={form.soil_type}
                  onChange={(e) => setForm({ ...form, soil_type: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm bg-white"
                >
                  <option value="Red Loam">Red Loam / செம்மண்</option>
                  <option value="Alluvial Clay">Alluvial Clay / வண்டல் களிமண்</option>
                  <option value="Black Cotton">Black Cotton / கரிசல் மண்</option>
                  <option value="Sandy Loam">Sandy Loam / மணல் கலந்த மண்</option>
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">Soil pH</label>
                  <input
                    type="number"
                    step="0.1"
                    value={form.soil_ph}
                    onChange={(e) => setForm({ ...form, soil_ph: parseFloat(e.target.value) || 6.5 })}
                    className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Land (Acres)</label>
                  <input
                    type="number"
                    step="0.5"
                    value={form.land_size}
                    onChange={(e) => setForm({ ...form, land_size: parseFloat(e.target.value) || 1 })}
                    className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">Season / பருவம்</label>
                  <select
                    value={form.season}
                    onChange={(e) => setForm({ ...form, season: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm bg-white"
                  >
                    <option value="Kharif">Kharif / குறுவை</option>
                    <option value="Rabi">Rabi / சம்பா</option>
                    <option value="Summer">Summer / கோடை</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Water / நீர் வசதி</label>
                  <select
                    value={form.water_availability}
                    onChange={(e) => setForm({ ...form, water_availability: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm bg-white"
                  >
                    <option value="High">High / அதிகம்</option>
                    <option value="Moderate">Moderate / மிதமானது</option>
                    <option value="Low">Low / குறைவு</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Avg Rainfall (mm)</label>
                <input
                  type="number"
                  value={form.rainfall_mm}
                  onChange={(e) => setForm({ ...form, rainfall_mm: parseFloat(e.target.value) || 0 })}
                  className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
                />
              </div>
              <Button type="submit" className="w-full" disabled={loading}>
                <Sprout className="w-4 h-4" />
                {loading ? 'Calculating...' : lang === 'ta' ? 'பயிர் பரிந்துரை பெறுக' : 'Get Recommendations'}
              </Button>
            </form>
          </CardContent>
        </Card>

        <div className="lg:col-span-2 space-y-4">
          {results.length === 0 ? (
            <Card>
              <CardContent className="p-10 text-center text-[#6B7280] space-y-2">
                <Sprout className="w-10 h-10 text-emerald-300 mx-auto" />
                <p className="text-sm">
                  {lang === 'ta'
                    ? 'இடதுபுறம் உள்ள படிவத்தை நிரப்பி பரிந்துரைகளைப் பெறுங்கள்.'
                    : 'Fill out your farm parameters on the left and click Get Recommendations.'}
                </p>
              </CardContent>
            </Card>
          ) : (
            results.map((rec, idx) => (
              <Card key={idx}>
                <CardContent className="p-6 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-lg font-extrabold text-[#166534] flex items-center gap-2">
                      <CheckCircle2 className="w-5 h-5 text-[#22C55E]" />
                      {rec.crop_ta} ({rec.crop_en})
                    </h3>
                    <Badge variant="green">{rec.duration}</Badge>
                  </div>
                  <p className="text-sm text-[#1F2937]">
                    {lang === 'ta' ? rec.reason_ta : rec.reason_en}
                  </p>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 text-xs">
                    <div className="p-3 rounded-xl bg-[#F8FAF7] border border-emerald-100">
                      <span className="font-bold text-[#166534]">Season: </span>
                      {rec.season}
                    </div>
                    <div className="p-3 rounded-xl bg-[#F8FAF7] border border-emerald-100">
                      <span className="font-bold text-[#166534]">Water Req: </span>
                      {rec.water_req}
                    </div>
                  </div>
                  <p className="text-xs text-[#6B7280] bg-emerald-50/50 p-3 rounded-xl">
                    <strong>Guidance:</strong> {rec.guidance}
                  </p>
                </CardContent>
              </Card>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
