import React, { useState, useEffect } from 'react';
import { Upload, ScanLine, AlertCircle, CheckCircle2, Loader2 } from 'lucide-react';
import api from '../services/api';
import { useLanguage } from '../contexts/LanguageContext';
import { useToast } from '../contexts/ToastContext';
import type { DiseaseScan } from '../types';
import { Card, CardContent, CardHeader } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';

export const DiseaseDetectionPage: React.FC = () => {
  const { lang } = useLanguage();
  const { showToast } = useToast();
  const [cropName, setCropName] = useState('Tomato');
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string>('');
  const [analyzing, setAnalyzing] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string>('');
  const [result, setResult] = useState<DiseaseScan | null>(null);
  const [history, setHistory] = useState<DiseaseScan[]>([]);
  const [modelConnected, setModelConnected] = useState<boolean>(true);
  const [dragOver, setDragOver] = useState(false);

  const loadHistory = () => {
    api.get('/disease-detection').then((res) => {
      setHistory(res.data.scans || []);
      setModelConnected(Boolean(res.data.model_connected));
    });
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleFileSelect = (selected: File | null) => {
    if (!selected) return;
    setFile(selected);
    setPreviewUrl(URL.createObjectURL(selected));
    setResult(null);
    setErrorMsg('');
  };

  const handleAnalyze = async () => {
    if (!file) {
      showToast(lang === 'ta' ? 'இலைப் படத்தை பதிவேற்றவும்' : 'Please upload a leaf image first.', 'error');
      return;
    }
    setAnalyzing(true);
    setErrorMsg('');
    setResult(null);

    try {
      const formData = new FormData();
      formData.append('image', file);
      formData.append('crop_name', cropName);

      const token = localStorage.getItem('velaan_token');
      const headers: Record<string, string> = {};
      if (token) {
        headers.Authorization = `Bearer ${token}`;
      }

      const resp = await fetch('/api/predict-disease', {
        method: 'POST',
        headers,
        body: formData,
      });
      const payload = await resp.json();

      if (!resp.ok) {
        const msg = payload?.error?.message || 'Disease prediction failed.';
        setErrorMsg(msg);
        showToast(msg, 'error');
        return;
      }

      setResult(payload.scan);
      loadHistory();
      showToast(lang === 'ta' ? 'ஆய்வு முடிந்தது' : 'Analysis complete', 'success');
    } catch {
      const msg = 'Unable to reach disease prediction API.';
      setErrorMsg(msg);
      showToast(msg, 'error');
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in-up">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#166534]">
            {lang === 'ta' ? 'பயிர் நோய் கண்டறிதல்' : 'Crop Disease Detection'}
          </h1>
          <p className="text-sm text-[#6B7280]">
            {lang === 'ta'
              ? 'பயிர் இலையின் புகைப்படத்தைப் பதிவேற்றி நோய் அறிகுறிகளைப் பரிசோதிக்கவும்.'
              : 'Upload a crop leaf image to run live AI disease classification and view recommended next steps.'}
          </p>
        </div>
        <Badge variant={modelConnected ? 'green' : 'red'}>
          {modelConnected ? 'Live AI Disease Model Connected' : 'No Trained Model / Vision API Configured'}
        </Badge>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <h2 className="text-base font-bold text-[#1F2937]">
              {lang === 'ta' ? 'இலைப் படம் பதிவேற்றம்' : 'Upload Leaf Image'}
            </h2>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="block text-xs font-semibold mb-1.5">
                {lang === 'ta' ? 'பயிர் வகை / Crop Type' : 'Crop Type'}
              </label>
              <select
                value={cropName}
                onChange={(e) => setCropName(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-gray-200 text-sm bg-white"
              >
                <option value="Tomato">Tomato / தக்காளி</option>
                <option value="Rice (Paddy)">Rice (Paddy) / நெல்</option>
                <option value="Banana">Banana / வாழை</option>
                <option value="Turmeric">Turmeric / மஞ்சள்</option>
                <option value="Brinjal">Brinjal / கத்திரிக்காய்</option>
              </select>
            </div>

            <label
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragOver(false);
                handleFileSelect(e.dataTransfer.files?.[0] || null);
              }}
              className={`flex flex-col items-center justify-center border-2 border-dashed rounded-2xl p-8 cursor-pointer transition-colors ${
                dragOver ? 'border-[#22C55E] bg-emerald-50' : 'border-emerald-200 bg-[#F8FAF7] hover:bg-emerald-50/40'
              }`}
            >
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="hidden"
                onChange={(e) => handleFileSelect(e.target.files?.[0] || null)}
              />
              {previewUrl ? (
                <img src={previewUrl} alt="Leaf preview" className="max-h-56 rounded-xl object-contain" />
              ) : (
                <div className="text-center space-y-2">
                  <Upload className="w-10 h-10 text-[#166534] mx-auto" />
                  <p className="text-sm font-semibold text-[#1F2937]">
                    {lang === 'ta' ? 'படத்தை இங்கே இழுத்து விடவும் அல்லது கிளிக் செய்யவும்' : 'Drag & drop leaf image here, or click to browse'}
                  </p>
                  <p className="text-xs text-[#6B7280]">JPG, PNG, WEBP up to 10MB</p>
                </div>
              )}
            </label>

            <Button onClick={handleAnalyze} disabled={analyzing} className="w-full" size="lg">
              {analyzing ? <Loader2 className="w-4 h-4 animate-spin" /> : <ScanLine className="w-4 h-4" />}
              {analyzing
                ? lang === 'ta'
                  ? 'ஆய்வு செய்கிறது...'
                  : 'Analyzing Crop...'
                : lang === 'ta'
                ? 'பயிரை ஆய்வு செய் (Analyze Crop)'
                : 'Analyze Crop'}
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <h2 className="text-base font-bold text-[#1F2937]">
              {lang === 'ta' ? 'ஆய்வு முடிவுகள்' : 'Analysis Result'}
            </h2>
          </CardHeader>
          <CardContent className="space-y-4">
            {errorMsg && (
              <div className="p-4 rounded-xl bg-red-50 border border-red-200 flex items-start gap-2 text-xs text-red-900">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{errorMsg}</span>
              </div>
            )}

            {result ? (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-xs text-[#6B7280]">
                      Crop: {result.crop_name} {result.model_backend ? `• ${result.model_backend}` : ''}
                    </p>
                    <h3 className="text-lg font-extrabold text-[#166534]">{result.predicted_disease}</h3>
                  </div>
                  <Badge variant="lime">
                    {result.confidence}% ({result.confidence_note || 'Uncalibrated model score'})
                  </Badge>
                </div>
                <div className="p-4 rounded-xl bg-[#F8FAF7] border border-emerald-100 space-y-2">
                  <p className="text-xs font-bold text-[#1F2937]">Symptoms:</p>
                  <p className="text-sm text-[#6B7280]">{result.symptoms || 'No symptoms reported.'}</p>
                </div>
                <div className="p-4 rounded-xl bg-emerald-50/60 border border-emerald-100 space-y-2">
                  <p className="text-xs font-bold text-[#166534] flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4" /> Recommended Next Steps:
                  </p>
                  <p className="text-sm text-[#1F2937]">{result.recommendations || 'Consult local agronomy expert.'}</p>
                </div>
              </div>
            ) : (
              <div className="h-64 flex flex-col items-center justify-center text-center text-[#6B7280] space-y-2">
                <ScanLine className="w-10 h-10 text-emerald-300" />
                <p className="text-sm">
                  {lang === 'ta'
                    ? 'இலைப் படத்தைப் பதிவேற்றி "Analyze Crop" பொத்தானை அழுத்தவும்.'
                    : 'Upload a crop leaf image and click Analyze Crop to run live inference.'}
                </p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Recent History */}
      <Card>
        <CardHeader>
          <h2 className="text-base font-bold text-[#1F2937]">
            {lang === 'ta' ? 'சமீபத்திய ஆய்வு வரலாறு' : 'Recent Scan History'}
          </h2>
        </CardHeader>
        <CardContent className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {history.length === 0 ? (
            <p className="text-xs text-[#6B7280] col-span-full">
              {lang === 'ta' ? 'இதுவரை ஆய்வு வரலாறு இல்லை.' : 'No scans recorded yet.'}
            </p>
          ) : (
            history.map((item) => (
              <div key={item.id} className="p-4 rounded-xl border border-emerald-100 bg-[#F8FAF7] space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-[#166534]">{item.crop_name}</span>
                  <Badge variant="green">Live</Badge>
                </div>
                <p className="text-sm font-bold text-[#1F2937]">{item.predicted_disease}</p>
                <p className="text-xs text-[#6B7280]">File: {item.image_name} • {item.confidence}%</p>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
};
