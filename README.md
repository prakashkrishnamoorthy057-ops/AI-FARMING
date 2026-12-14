# AI Farming Assistant + Velaan Market

**Tagline:** *"Smart Farming. Better Decisions. Sustainable Future."*

A unified, bilingual (Tamil + English) agricultural SaaS platform combining **AI Farming Intelligence** and **Velaan Market** (direct farm-to-buyer marketplace) inside one single React + TypeScript + Vite + Python Flask application.

## Architecture

- **Frontend (`frontend/`)**: React 19, TypeScript, Vite, Tailwind CSS v4, Lucide React Icons, Recharts, React Router, Axios, Noto Sans Tamil font.
- **Backend (`backend/`)**: Python Flask REST API, SQLite (`velaan_agri.db`), HMAC-SHA256 JWT authentication, atomic order stock reservation.

## Unified Modules & Routes

- `/` — Bilingual Landing Page (Tamil & English)
- `/login` — Shared Login & Registration (Farmer / Buyer)
- `/dashboard` — Farmer Dashboard Overview (Weather summary, Crop health, Charts, Prominent Velaan Market CTA)
- `/disease-detection` — Crop Leaf Disease Detection (Drag & drop upload, preview, clearly labelled demo prediction unless live ML model connected)
- `/weather` — Weather Intelligence (Open-Meteo live API with clean demo fallback)
- `/crop-recommendation` — AI Crop Recommendation
- `/smart-irrigation` — Smart Irrigation (explicitly reports sensor connection status; no fake IoT readings)
- `/market-prices` — Agricultural Market Prices (Mandi comparison table & trend chart)
- `/ai-assistant` — ChatGPT-style Bilingual AI Farming Chatbot (supports `GEMINI_API_KEY` on backend)
- `/velaan-market` — Velaan Market (All 8 agricultural categories, Tamil/English search, instant price calculation, stock validation)
- `/my-products` — Farmer Product Listing & Inventory Management
- `/my-orders` — Buyer Order History & Farmer Order Status Management
- `/settings` — Language Preference & Farm Profile Editor

## Installation & Run Commands

### 1. Start the Backend (Flask API on port 5000)

```powershell
cd c:\Users\prakashh\Downloads\ai-farming-assistant\backend
& "C:\Users\prakashh\AppData\Local\Python\bin\python.exe" -m pip install -r requirements.txt
& "C:\Users\prakashh\AppData\Local\Python\bin\python.exe" app.py
```

*(Optional)* Set `GEMINI_API_KEY` in your environment before running `app.py` to enable live Gemini AI responses in the chatbot.

### 2. Start the Frontend (Vite Dev Server on port 5173)

```powershell
cd c:\Users\prakashh\Downloads\ai-farming-assistant\frontend
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173` in your browser.

### Demo Accounts

- **Farmer:** `farmer@velaan.in` / `Farmer@123`
- **Buyer:** `buyer@velaan.in` / `Buyer@123`

## Backend Integration Notes

- **AI Chatbot:** Ready for Gemini API (`GEMINI_API_KEY` env var on backend); uses clearly labelled `[Demo Assistant]` fallback when unset.
- **Disease Detection:** Clearly labelled Demo Prediction mode until a TensorFlow/PyTorch/Plant.id endpoint is connected.
- **Smart Irrigation:** Clearly reports `No Physical Sensor Connected` until an IoT endpoint (`IOT_SENSOR_ENDPOINT`) is configured.
- **Market Prices:** Uses a reference Tamil Nadu mandi dataset until an Agmarknet / data.gov.in API key is configured.
