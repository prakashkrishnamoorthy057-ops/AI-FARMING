import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Leaf, LogIn, UserPlus } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { useLanguage } from '../contexts/LanguageContext';
import { useToast } from '../contexts/ToastContext';
import { Button } from '../components/ui/Button';
import type { UserRole } from '../types';

export const LoginPage: React.FC = () => {
  const { login, register } = useAuth();
  const { lang } = useLanguage();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<UserRole>('farmer');
  const [phone, setPhone] = useState('');
  const [farmName, setFarmName] = useState('');
  const [location, setLocation] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email, password);
        showToast(lang === 'ta' ? 'வெற்றிகரமாக உள்நுழைந்தீர்கள்!' : 'Logged in successfully!', 'success');
      } else {
        await register({
          name,
          email,
          password,
          role,
          phone,
          preferred_lang: lang,
          farm_name: farmName,
          location,
        });
        showToast(lang === 'ta' ? 'கணக்கு உருவாக்கப்பட்டது!' : 'Account created!', 'success');
      }
      navigate('/dashboard');
    } catch (err: any) {
      showToast(err?.response?.data?.error || 'Authentication failed', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F8FAF7] flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-white rounded-3xl border border-emerald-100 shadow-lg p-8 space-y-6">
        <div className="text-center space-y-2">
          <Link to="/" className="inline-flex items-center gap-2">
            <div className="w-10 h-10 rounded-xl bg-[#166534] flex items-center justify-center">
              <Leaf className="w-5 h-5 text-[#A3E635]" />
            </div>
            <span className="font-extrabold text-[#166534] text-lg">AI Farming + Velaan</span>
          </Link>
          <p className="text-xs text-[#6B7280]">
            {lang === 'ta'
              ? 'விவசாயி டாஷ்போர்டு & வேளாண் மார்க்கெட் ஒரே கணக்கு'
              : 'One unified account for Farmer Dashboard & Velaan Market'}
          </p>
        </div>

        <div className="grid grid-cols-2 gap-2 p-1 bg-emerald-50 rounded-xl">
          <button
            type="button"
            onClick={() => setMode('login')}
            className={`py-2 text-xs font-bold rounded-lg cursor-pointer ${
              mode === 'login' ? 'bg-[#166534] text-white' : 'text-[#166534]'
            }`}
          >
            {lang === 'ta' ? 'உள்நுழைவு (Login)' : 'Login'}
          </button>
          <button
            type="button"
            onClick={() => setMode('register')}
            className={`py-2 text-xs font-bold rounded-lg cursor-pointer ${
              mode === 'register' ? 'bg-[#166534] text-white' : 'text-[#166534]'
            }`}
          >
            {lang === 'ta' ? 'பதிவு செய் (Register)' : 'Register'}
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === 'register' && (
            <>
              <div>
                <label className="block text-xs font-semibold mb-1">
                  {lang === 'ta' ? 'பெயர் / Full Name' : 'Full Name'}
                </label>
                <input
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-gray-200 text-sm focus:outline-none focus:border-[#166534]"
                  placeholder="Murugan K"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">Role</label>
                  <select
                    value={role}
                    onChange={(e) => setRole(e.target.value as UserRole)}
                    className="w-full px-3 py-2.5 rounded-xl border border-gray-200 text-sm bg-white"
                  >
                    <option value="farmer">Farmer / விவசாயி</option>
                    <option value="buyer">Buyer / வாங்குபவர்</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Phone</label>
                  <input
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    className="w-full px-3 py-2.5 rounded-xl border border-gray-200 text-sm"
                    placeholder="+91 98765..."
                  />
                </div>
              </div>
              {role === 'farmer' && (
                <div className="grid grid-cols-2 gap-3">
                  <input
                    value={farmName}
                    onChange={(e) => setFarmName(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
                    placeholder="Farm Name"
                  />
                  <input
                    value={location}
                    onChange={(e) => setLocation(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
                    placeholder="Location / இடம்"
                  />
                </div>
              )}
            </>
          )}

          <div>
            <label className="block text-xs font-semibold mb-1">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-gray-200 text-sm focus:outline-none focus:border-[#166534]"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-gray-200 text-sm focus:outline-none focus:border-[#166534]"
            />
          </div>

          <Button type="submit" className="w-full" disabled={submitting}>
            {mode === 'login' ? <LogIn className="w-4 h-4" /> : <UserPlus className="w-4 h-4" />}
            {submitting ? 'Please wait...' : mode === 'login' ? 'Login' : 'Create Account'}
          </Button>
        </form>
      </div>
    </div>
  );
};
