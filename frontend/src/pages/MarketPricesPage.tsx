import React, { useEffect, useState, useCallback } from 'react';
import { Search, Plus } from 'lucide-react';
import api from '../services/api';
import { useAuth } from '../contexts/AuthContext';
import { useLanguage } from '../contexts/LanguageContext';
import { useToast } from '../contexts/ToastContext';
import { Card, CardContent, CardHeader } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';

export const MarketPricesPage: React.FC = () => {
  const { user } = useAuth();
  const { lang } = useLanguage();
  const { showToast } = useToast();
  const [crop, setCrop] = useState('');
  const [stateFilter, setStateFilter] = useState('all');
  const [districtFilter, setDistrictFilter] = useState('all');
  const [prices, setPrices] = useState<any[]>([]);
  const [notice, setNotice] = useState('');
  const [newPrice, setNewPrice] = useState({
    crop_ta: '',
    crop_en: '',
    market: '',
    district: 'Coimbatore',
    min_price: '',
    max_price: '',
    modal_price: '',
  });

  const loadPrices = useCallback(() => {
    api
      .get('/market-prices', {
        params: { crop, state: stateFilter, district: districtFilter },
      })
      .then((res) => {
        setPrices(res.data.prices || []);
        setNotice(res.data.notice || '');
      });
  }, [crop, stateFilter, districtFilter]);

  useEffect(() => {
    loadPrices();
  }, [loadPrices]);

  const handleAddPrice = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/market-prices', newPrice);
      showToast(lang === 'ta' ? 'சந்தை விலை சேமிக்கப்பட்டது' : 'Market price recorded!', 'success');
      setNewPrice({ crop_ta: '', crop_en: '', market: '', district: 'Coimbatore', min_price: '', max_price: '', modal_price: '' });
      loadPrices();
    } catch (err: any) {
      showToast(err?.response?.data?.error?.message || 'Failed to save price', 'error');
    }
  };

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#166534]">
            {lang === 'ta' ? 'வேளாண் சந்தை விலை நிலவரம்' : 'Agricultural Market Prices'}
          </h1>
          <p className="text-sm text-[#6B7280]">{notice}</p>
        </div>
        <Badge variant="amber">Reference Mandi Dataset</Badge>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div className="relative">
            <Search className="w-4 h-4 text-gray-400 absolute left-3 top-3" />
            <input
              value={crop}
              onChange={(e) => setCrop(e.target.value)}
              placeholder={lang === 'ta' ? 'பயிர் தேடு (தக்காளி, Tomato...)' : 'Search crop (Tomato, தக்காளி...)'}
              className="w-full pl-9 pr-3 py-2 rounded-xl border border-gray-200 text-sm"
            />
          </div>
          <select
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            className="px-3 py-2 rounded-xl border border-gray-200 text-sm bg-white"
          >
            <option value="all">All States</option>
            <option value="Tamil Nadu">Tamil Nadu</option>
          </select>
          <select
            value={districtFilter}
            onChange={(e) => setDistrictFilter(e.target.value)}
            className="px-3 py-2 rounded-xl border border-gray-200 text-sm bg-white"
          >
            <option value="all">All Districts</option>
            <option value="Coimbatore">Coimbatore</option>
            <option value="Dindigul">Dindigul</option>
            <option value="Erode">Erode</option>
            <option value="Thanjavur">Thanjavur</option>
            <option value="Dharmapuri">Dharmapuri</option>
            <option value="Trichy">Trichy</option>
            <option value="Krishnagiri">Krishnagiri</option>
            <option value="Salem">Salem</option>
          </select>
        </CardContent>
      </Card>

      {/* Comparison Table */}
      <Card>
        <CardHeader>
          <h2 className="text-base font-bold">
            {lang === 'ta' ? 'மண்டி விலை ஒப்பீட்டுப் பட்டியல் (₹ / குவிண்டால்)' : 'Mandi Price Comparison (₹ / Quintal)'}
          </h2>
        </CardHeader>
        <CardContent className="overflow-x-auto p-0">
          <table className="w-full text-sm text-left">
            <thead className="bg-emerald-50 text-[#166534] text-xs uppercase">
              <tr>
                <th className="px-4 py-3">Crop</th>
                <th className="px-4 py-3">Market</th>
                <th className="px-4 py-3">District</th>
                <th className="px-4 py-3">Min (₹)</th>
                <th className="px-4 py-3">Max (₹)</th>
                <th className="px-4 py-3">Modal (₹)</th>
                <th className="px-4 py-3">Updated</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {prices.map((row, idx) => (
                <tr key={idx} className="hover:bg-[#F8FAF7]">
                  <td className="px-4 py-3 font-bold text-[#1F2937]">
                    {row.crop_ta} ({row.crop_en})
                  </td>
                  <td className="px-4 py-3 text-[#6B7280]">{row.market}</td>
                  <td className="px-4 py-3">{row.district}</td>
                  <td className="px-4 py-3">₹{row.min_price}</td>
                  <td className="px-4 py-3">₹{row.max_price}</td>
                  <td className="px-4 py-3 font-extrabold text-[#166534]">₹{row.modal_price}</td>
                  <td className="px-4 py-3 text-xs text-[#6B7280]">{row.updated}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>

      {/* User-Reported Market Price Entry */}
      {user && (
        <Card>
          <CardHeader>
            <h2 className="text-base font-bold flex items-center gap-2">
              <Plus className="w-4 h-4 text-[#22C55E]" />
              {lang === 'ta' ? 'சந்தை விலை பதிவு செய்' : 'Record Observed Market Price'}
            </h2>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleAddPrice} className="grid grid-cols-1 sm:grid-cols-4 gap-3">
              <input
                required
                value={newPrice.crop_en}
                onChange={(e) => setNewPrice({ ...newPrice, crop_en: e.target.value })}
                placeholder="Crop (English)"
                className="px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
              <input
                value={newPrice.crop_ta}
                onChange={(e) => setNewPrice({ ...newPrice, crop_ta: e.target.value })}
                placeholder="பயிர் (தமிழ்)"
                className="px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
              <input
                required
                value={newPrice.market}
                onChange={(e) => setNewPrice({ ...newPrice, market: e.target.value })}
                placeholder="Market Name"
                className="px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
              <input
                required
                value={newPrice.district}
                onChange={(e) => setNewPrice({ ...newPrice, district: e.target.value })}
                placeholder="District"
                className="px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
              <input
                type="number"
                required
                value={newPrice.min_price}
                onChange={(e) => setNewPrice({ ...newPrice, min_price: e.target.value })}
                placeholder="Min ₹"
                className="px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
              <input
                type="number"
                required
                value={newPrice.max_price}
                onChange={(e) => setNewPrice({ ...newPrice, max_price: e.target.value })}
                placeholder="Max ₹"
                className="px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
              <input
                type="number"
                required
                value={newPrice.modal_price}
                onChange={(e) => setNewPrice({ ...newPrice, modal_price: e.target.value })}
                placeholder="Modal ₹"
                className="px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
              <Button type="submit">Save Price</Button>
            </form>
          </CardContent>
        </Card>
      )}
    </div>
  );
};
