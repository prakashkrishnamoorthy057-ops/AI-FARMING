import React from 'react';
import { Link } from 'react-router-dom';
import {
  Leaf,
  ScanLine,
  CloudSun,
  Sprout,
  Droplets,
  TrendingUp,
  Store,
  Bot,
  ArrowRight,
  Globe,
  ShieldCheck,
  Phone,
  Mail,
} from 'lucide-react';
import { useLanguage } from '../contexts/LanguageContext';
import { t } from '../utils/translations';
import { Button } from '../components/ui/Button';

export const LandingPage: React.FC = () => {
  const { lang, toggleLang } = useLanguage();
  const dict = t(lang);

  const features = [
    {
      icon: ScanLine,
      titleTa: 'பயிர் நோய் கண்டறிதல்',
      titleEn: 'Crop Disease Detection',
      descTa: 'இலைப் படங்களைப் பதிவேற்றி நோய்களைக் கண்டறிந்து உடனடி தீர்வுகளைப் பெறுங்கள்.',
      descEn: 'Upload leaf photos for disease analysis, symptoms breakdown, and actionable next steps.',
      to: '/disease-detection',
    },
    {
      icon: CloudSun,
      titleTa: 'வானிலை முன்னறிவிப்பு',
      titleEn: 'Weather Intelligence',
      descTa: '7 நாள் மழை, வெப்பநிலை மற்றும் வேளாண் செயல்பாடு ஆலோசனைகள்.',
      descEn: '7-day forecast, rain probability alerts, and farm activity scheduling.',
      to: '/weather',
    },
    {
      icon: Sprout,
      titleTa: 'AI பயிர் பரிந்துரை',
      titleEn: 'AI Crop Recommendation',
      descTa: 'மண் வகை, pH, பருவம் மற்றும் நீர் வசதிக்கு ஏற்ப சிறந்த பயிர் தேர்வு.',
      descEn: 'Tailored crop selection based on soil type, pH, season, and water availability.',
      to: '/crop-recommendation',
    },
    {
      icon: Droplets,
      titleTa: 'ஸ்மார்ட் பாசனம்',
      titleEn: 'Smart Irrigation',
      descTa: 'நீர் சேமிப்பு மற்றும் வானிலை அடிப்படையிலான பாசன வழிகாட்டுதல்.',
      descEn: 'Water usage tracking and weather-aware irrigation status guidance.',
      to: '/smart-irrigation',
    },
    {
      icon: TrendingUp,
      titleTa: 'சந்தை விலை நிலவரம்',
      titleEn: 'Agricultural Market Prices',
      descTa: 'மாவட்டம் மற்றும் மண்டி வாரியான குறைந்தபட்ச, அதிகபட்ச விலை ஒப்பீடு.',
      descEn: 'District & mandi-wise min, max, and modal price comparison charts.',
      to: '/market-prices',
    },
    {
      icon: Store,
      titleTa: 'வேளாண் மார்க்கெட்',
      titleEn: 'Velaan Market Marketplace',
      descTa: 'காய்கறிகள், பழங்கள், அரிசி, சிறுதானியங்கள் மற்றும் மசாலாக்களை நேரடியாக விற்கவும் வாங்கவும்.',
      descEn: 'Direct farm-to-buyer marketplace for vegetables, fruits, rice, millets, pulses & spices.',
      to: '/velaan-market',
    },
  ];

  return (
    <div className="min-h-screen bg-[#F8FAF7] text-[#1F2937]">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-emerald-100">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-[#166534] flex items-center justify-center">
              <Leaf className="w-5 h-5 text-[#A3E635]" />
            </div>
            <span className="font-extrabold text-[#166534] text-sm sm:text-base">
              AI FARMING ASSISTANT
            </span>
          </Link>

          <nav className="hidden lg:flex items-center gap-6 text-sm font-semibold text-[#1F2937]">
            <a href="#home" className="hover:text-[#166534]">{dict.nav.home}</a>
            <a href="#features" className="hover:text-[#166534]">{dict.nav.features}</a>
            <Link to="/dashboard" className="hover:text-[#166534]">{dict.nav.dashboard}</Link>
            <Link to="/velaan-market" className="hover:text-[#166534]">{dict.nav.market}</Link>
            <a href="#about" className="hover:text-[#166534]">{dict.nav.about}</a>
            <a href="#contact" className="hover:text-[#166534]">{dict.nav.contact}</a>
          </nav>

          <div className="flex items-center gap-2.5">
            <button
              onClick={toggleLang}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-emerald-200 text-xs font-bold text-[#166534] hover:bg-emerald-50 cursor-pointer"
            >
              <Globe className="w-3.5 h-3.5" />
              {lang === 'ta' ? 'தமிழ்' : 'English'}
            </button>
            <Link
              to="/login"
              className="hidden sm:inline-flex px-3.5 py-2 rounded-xl text-sm font-semibold text-[#166534] hover:bg-emerald-50"
            >
              {dict.nav.login}
            </Link>
            <Link to="/dashboard">
              <Button size="sm">{dict.nav.getStarted}</Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section
        id="home"
        className="relative overflow-hidden bg-[#14532d] text-white"
        style={{
          backgroundImage:
            'linear-gradient(120deg, rgba(20, 83, 45, 0.94), rgba(22, 101, 52, 0.84)), url("https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=1800&q=80")',
          backgroundSize: 'cover',
          backgroundPosition: 'center',
        }}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 sm:py-28 relative z-10">
          <div className="max-w-3xl space-y-6 animate-fade-in-up">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/10 border border-white/20 text-xs font-semibold text-[#A3E635]">
              <Bot className="w-4 h-4" />
              <span>{dict.tagline}</span>
            </div>

            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold leading-tight tracking-tight">
              {dict.hero.heading}
            </h1>

            <p className="text-xl sm:text-2xl font-bold text-emerald-100 leading-relaxed">
              {dict.hero.subheading}{' '}
              <span className="text-[#A3E635] underline decoration-[#22C55E] underline-offset-4">
                {dict.hero.highlight}
              </span>
            </p>

            <p className="text-base sm:text-lg font-semibold text-emerald-200 tracking-wide">
              {dict.hero.englishTagline}
            </p>

            <p className="text-sm sm:text-base text-emerald-50/90 leading-relaxed max-w-2xl">
              {dict.hero.description}
            </p>

            <div className="flex flex-wrap items-center gap-4 pt-2">
              <Link to="/dashboard">
                <Button size="lg" variant="secondary" className="text-base">
                  {dict.hero.exploreDashboard}
                  <ArrowRight className="w-4 h-4" />
                </Button>
              </Link>
              <a href="#features">
                <Button
                  size="lg"
                  variant="outline"
                  className="bg-white/10 border-white/30 text-white hover:bg-white/20"
                >
                  {dict.hero.discoverFeatures}
                </Button>
              </a>
            </div>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section id="features" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 sm:py-20">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-3xl font-extrabold text-[#166534]">
            {lang === 'ta'
              ? 'ஒருங்கிணைந்த ஸ்மார்ட் விவசாய தளம்'
              : 'One Unified Agricultural Intelligence Platform'}
          </h2>
          <p className="text-sm sm:text-base text-[#6B7280] mt-3">
            {lang === 'ta'
              ? 'விவசாய டாஷ்போர்டு மற்றும் வேளாண் மார்க்கெட் இரண்டும் ஒரே செயலியில் தடையின்றி இணைக்கப்பட்டுள்ளன.'
              : 'Farmer Dashboard and Velaan Market seamlessly integrated into one single bilingual SaaS application.'}
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {features.map((f) => {
            const Icon = f.icon;
            return (
              <Link
                key={f.to}
                to={f.to}
                className="group bg-white rounded-2xl border border-emerald-100 p-6 shadow-sm hover:shadow-lg hover:border-[#22C55E] transition-all"
              >
                <div className="w-12 h-12 rounded-xl bg-emerald-50 text-[#166534] flex items-center justify-center mb-4 group-hover:bg-[#166534] group-hover:text-white transition-colors">
                  <Icon className="w-6 h-6" />
                </div>
                <h3 className="text-lg font-bold text-[#1F2937] mb-2">
                  {lang === 'ta' ? f.titleTa : f.titleEn}
                </h3>
                <p className="text-sm text-[#6B7280] leading-relaxed">
                  {lang === 'ta' ? f.descTa : f.descEn}
                </p>
              </Link>
            );
          })}
        </div>
      </section>

      {/* About & Contact */}
      <section id="about" className="bg-white border-t border-emerald-100 py-14">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 md:grid-cols-2 gap-10 items-center">
          <div className="space-y-4">
            <div className="inline-flex items-center gap-2 text-xs font-bold text-[#166534] bg-emerald-50 px-3 py-1 rounded-full">
              <ShieldCheck className="w-4 h-4" />
              {dict.nav.about}
            </div>
            <h3 className="text-2xl font-extrabold text-[#1F2937]">
              {lang === 'ta'
                ? 'விவசாயிகளின் வருமானத்தை உயர்த்தும் நேரடி டிஜிட்டல் பாலம்'
                : 'Empowering Farmers with AI Insights & Direct Market Access'}
            </h3>
            <p className="text-sm text-[#6B7280] leading-relaxed">
              {lang === 'ta'
                ? 'இடைத்தரகர்கள் இன்றி விவசாயிகள் தங்கள் காய்கறிகள், பழங்கள், அரிசி, சிறுதானியங்கள் மற்றும் மசாலாக்களை நேரடியாக விற்பனை செய்யவும், AI உதவியுடன் சரியான முடிவுகளை எடுக்கவும் இந்த தளம் உருவாக்கப்பட்டுள்ளது.'
                : 'Built to help farmers make data-backed decisions on crop health, weather, and irrigation while selling all categories of produce directly to buyers.'}
            </p>
          </div>

          <div id="contact" className="bg-[#F8FAF7] rounded-2xl border border-emerald-100 p-6 space-y-3">
            <h4 className="font-bold text-[#166534] text-lg">{dict.nav.contact}</h4>
            <p className="text-sm text-[#6B7280] flex items-center gap-2">
              <Phone className="w-4 h-4 text-[#22C55E]" /> +91 1800-425-FARM (Agri Support)
            </p>
            <p className="text-sm text-[#6B7280] flex items-center gap-2">
              <Mail className="w-4 h-4 text-[#22C55E]" /> support@velaanagri.in
            </p>
            <p className="text-xs text-[#6B7280] pt-2">
              Coimbatore & Thanjavur Agri-Tech Hub, Tamil Nadu, India
            </p>
          </div>
        </div>
      </section>
    </div>
  );
};
