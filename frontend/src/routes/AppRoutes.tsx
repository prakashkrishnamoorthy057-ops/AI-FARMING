import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { LandingPage } from '../pages/LandingPage';
import { LoginPage } from '../pages/LoginPage';
import { DashboardOverview } from '../pages/DashboardOverview';
import { DiseaseDetectionPage } from '../pages/DiseaseDetectionPage';
import { WeatherIntelligencePage } from '../pages/WeatherIntelligencePage';
import { CropRecommendationPage } from '../pages/CropRecommendationPage';
import { SmartIrrigationPage } from '../pages/SmartIrrigationPage';
import { MarketPricesPage } from '../pages/MarketPricesPage';
import { AiAssistantPage } from '../pages/AiAssistantPage';
import { VelaanMarketPage } from '../pages/VelaanMarketPage';
import { MyProductsPage } from '../pages/MyProductsPage';
import { MyOrdersPage } from '../pages/MyOrdersPage';
import { SettingsPage } from '../pages/SettingsPage';

export const AppRoutes: React.FC = () => (
  <Routes>
    <Route path="/" element={<LandingPage />} />
    <Route path="/login" element={<LoginPage />} />

    <Route element={<DashboardLayout />}>
      <Route path="/dashboard" element={<DashboardOverview />} />
      <Route path="/disease-detection" element={<DiseaseDetectionPage />} />
      <Route path="/weather" element={<WeatherIntelligencePage />} />
      <Route path="/crop-recommendation" element={<CropRecommendationPage />} />
      <Route path="/smart-irrigation" element={<SmartIrrigationPage />} />
      <Route path="/market-prices" element={<MarketPricesPage />} />
      <Route path="/ai-assistant" element={<AiAssistantPage />} />
      <Route path="/velaan-market" element={<VelaanMarketPage />} />
      <Route path="/my-products" element={<MyProductsPage />} />
      <Route path="/my-orders" element={<MyOrdersPage />} />
      <Route path="/settings" element={<SettingsPage />} />
    </Route>

    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes>
);
