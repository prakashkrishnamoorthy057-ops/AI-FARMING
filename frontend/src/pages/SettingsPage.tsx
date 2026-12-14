import React, { useState, useEffect } from 'react';
import { Save, Globe } from 'lucide-react';
import api from '../services/api';
import { useAuth } from '../contexts/AuthContext';
import { useLanguage } from '../contexts/LanguageContext';
import { useToast } from '../contexts/ToastContext';
import { Card, CardContent, CardHeader } from '../components/ui/Card';
import { Button } from '../components/ui/Button';

export const SettingsPage: React.FC = () => {
  const { user, farm, refreshProfile } = useAuth();
  const { lang, setLang } = useLanguage();
  const { showToast } = useToast();

  const [farmForm, setFarmForm] = useState({
    farm_name: '',
    location: '',
    district: '',
    soil_type: 'Red Loam',
    soil_ph: 6.8,
    land_size_acres: 4.5,
    primary_crops: '',
    irrigation_type: 'Drip Irrigation',
  });

  useEffect(() => {
    if (farm) {
      setFarmForm({
        farm_name: farm.farm_name || '',
        location: farm.location || '',
        district: farm.district || '',
        soil_type: farm.soil_type || 'Red Loam',
        soil_ph: farm.soil_ph || 6.8,
        land_size_acres: farm.land_size_acres || 4.5,
        primary_crops: farm.primary_crops || '',
        irrigation_type: farm.irrigation_type || 'Drip Irrigation',
      });
    }
  }, [farm]);

  const handleSaveFarm = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.put('/farm', farmForm);
      await refreshProfile();
      showToast(lang === 'ta' ? 'பண்ணை விவரங்கள் சேமிக்கப்பட்டன' : 'Farm profile updated!', 'success');
    } catch {
      showToast('Please login to save farm settings', 'error');
    }
  };

  return (
    <div className="space-y-6 animate-fade-in-up max-w-3xl">
      <h1 className="text-2xl font-extrabold text-[#166534]">
        {lang === 'ta' ? 'அமைப்புகள்' : 'Settings'}
      </h1>

      <Card>
        <CardHeader>
          <h2 className="text-base font-bold flex items-center gap-2">
            <Globe className="w-4 h-4 text-[#166534]" />
            {lang === 'ta' ? 'மொழி தேர்வு / Language Preference' : 'Language Preference'}
          </h2>
        </CardHeader>
        <CardContent className="flex gap-3">
          <Button variant={lang === 'ta' ? 'primary' : 'outline'} onClick={() => setLang('ta')}>
            தமிழ் (Primary Tamil)
          </Button>
          <Button variant={lang === 'en' ? 'primary' : 'outline'} onClick={() => setLang('en')}>
            English (Primary English)
          </Button>
        </CardContent>
      </Card>

      {user && (
        <Card>
          <CardHeader>
            <h2 className="text-base font-bold">
              {lang === 'ta' ? 'பண்ணை விவரங்கள்' : 'Farm Details'}
            </h2>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSaveFarm} className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold mb-1">Farm Name</label>
                <input
                  value={farmForm.farm_name}
                  onChange={(e) => setFarmForm({ ...farmForm, farm_name: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Location</label>
                <input
                  value={farmForm.location}
                  onChange={(e) => setFarmForm({ ...farmForm, location: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">District</label>
                <input
                  value={farmForm.district}
                  onChange={(e) => setFarmForm({ ...farmForm, district: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Soil Type</label>
                <input
                  value={farmForm.soil_type}
                  onChange={(e) => setFarmForm({ ...farmForm, soil_type: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
                />
              </div>
              <div className="sm:col-span-2">
                <Button type="submit">
                  <Save className="w-4 h-4" />
                  {lang === 'ta' ? 'விவரங்களை சேமி' : 'Save Farm Settings'}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}
    </div>
  );
};
