import React, { createContext, useContext, useState, useEffect } from 'react';
import type { Language } from '../types';
import api from '../services/api';

interface LanguageContextType {
  lang: Language;
  setLang: (lang: Language) => void;
  toggleLang: () => void;
}

const LanguageContext = createContext<LanguageContextType>({
  lang: 'ta',
  setLang: () => {},
  toggleLang: () => {},
});

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [lang, setLangState] = useState<Language>(() => {
    const saved = localStorage.getItem('velaan_lang');
    return saved === 'en' ? 'en' : 'ta';
  });

  useEffect(() => {
    localStorage.setItem('velaan_lang', lang);
    document.documentElement.lang = lang;
  }, [lang]);

  const setLang = (newLang: Language) => {
    setLangState(newLang);
    if (localStorage.getItem('velaan_token')) {
      api.patch('/auth/language', { preferred_lang: newLang }).catch(() => {});
    }
  };

  const toggleLang = () => setLang(lang === 'ta' ? 'en' : 'ta');

  return (
    <LanguageContext.Provider value={{ lang, setLang, toggleLang }}>
      {children}
    </LanguageContext.Provider>
  );
};

export const useLanguage = () => useContext(LanguageContext);
