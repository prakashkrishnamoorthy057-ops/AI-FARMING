import React, { useEffect, useState, useCallback } from 'react';
import { Plus, Trash2, Edit3, Package } from 'lucide-react';
import { Link } from 'react-router-dom';
import api from '../services/api';
import type { Category, Product } from '../types';
import { useAuth } from '../contexts/AuthContext';
import { useLanguage } from '../contexts/LanguageContext';
import { useToast } from '../contexts/ToastContext';
import { Card, CardContent, CardHeader } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';

const UNITS = ['Kilogram', 'Gram', 'Quintal', 'Bag', 'Piece', 'Litre'];

export const MyProductsPage: React.FC = () => {
  const { user } = useAuth();
  const { lang } = useLanguage();
  const { showToast } = useToast();

  const [categories, setCategories] = useState<Category[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editPrice, setEditPrice] = useState<number>(0);
  const [editQty, setEditQty] = useState<number>(0);

  const [form, setForm] = useState({
    name_ta: '',
    name_en: '',
    category_id: '',
    image_url: '',
    description_ta: '',
    description_en: '',
    quantity_available: 100,
    unit: 'Kilogram',
    price_per_unit: 40,
    min_order: 1,
    grade: 'Grade A',
    harvest_date: new Date().toISOString().slice(0, 10),
    farm_location: 'Coimbatore, Tamil Nadu',
    delivery_mode: 'Both',
  });

  const loadProducts = useCallback(() => {
    if (!user) return;
    api.get('/products', { params: { farmer_id: user.id } }).then((res) => setProducts(res.data.products || []));
  }, [user]);

  useEffect(() => {
    api.get('/categories').then((res) => {
      const cats = res.data.categories || [];
      setCategories(cats);
      if (cats.length > 0) setForm((f) => ({ ...f, category_id: cats[0].id }));
    });
    loadProducts();
  }, [loadProducts]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/products', form);
      showToast(lang === 'ta' ? 'பொருள் வெற்றிகரமாக சேர்க்கப்பட்டது!' : 'Product listed on Velaan Market!', 'success');
      setForm((f) => ({ ...f, name_ta: '', name_en: '', description_ta: '', description_en: '' }));
      loadProducts();
    } catch (err: any) {
      showToast(err?.response?.data?.error || 'Failed to add product', 'error');
    }
  };

  const handleSaveEdit = async (id: string) => {
    try {
      await api.patch(`/products/${id}`, { price_per_unit: editPrice, quantity_available: editQty });
      showToast(lang === 'ta' ? 'பொருள் விவரம் புதுப்பிக்கப்பட்டது' : 'Product updated', 'success');
      setEditingId(null);
      loadProducts();
    } catch {
      showToast('Update failed', 'error');
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.delete(`/products/${id}`);
      showToast(lang === 'ta' ? 'பொருள் நீக்கப்பட்டது' : 'Listing removed', 'info');
      loadProducts();
    } catch {
      showToast('Delete failed', 'error');
    }
  };

  if (!user) {
    return (
      <Card>
        <CardContent className="p-10 text-center space-y-4">
          <Package className="w-10 h-10 text-[#166534] mx-auto" />
          <p className="text-sm text-[#6B7280]">
            {lang === 'ta'
              ? 'உங்கள் விளைபொருட்களைப் பட்டியலிட உள்நுழையவும்.'
              : 'Please login as a farmer to list and manage your products.'}
          </p>
          <Link to="/login">
            <Button>{lang === 'ta' ? 'உள்நுழைவு' : 'Login'}</Button>
          </Link>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in-up">
      <h1 className="text-2xl font-extrabold text-[#166534]">
        {lang === 'ta' ? 'எனது பொருட்கள் & இருப்பு மேலாண்மை' : 'My Products & Inventory'}
      </h1>

      <Card>
        <CardHeader>
          <h2 className="text-base font-bold flex items-center gap-2">
            <Plus className="w-4 h-4 text-[#22C55E]" />
            {lang === 'ta' ? 'புதிய விளைபொருள் சேர்க்க' : 'List New Agricultural Product'}
          </h2>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleCreate} className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold mb-1">பொருளின் பெயர் (Tamil Name)</label>
              <input
                value={form.name_ta}
                onChange={(e) => setForm({ ...form, name_ta: e.target.value })}
                placeholder="எ.கா. தக்காளி"
                className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Product Name (English)</label>
              <input
                value={form.name_en}
                onChange={(e) => setForm({ ...form, name_en: e.target.value })}
                placeholder="e.g. Tomato"
                className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">வகை / Category</label>
              <select
                value={form.category_id}
                onChange={(e) => setForm({ ...form, category_id: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm bg-white"
              >
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name_ta} ({c.name_en})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">அளவு / Quantity</label>
              <input
                type="number"
                required
                value={form.quantity_available}
                onChange={(e) => setForm({ ...form, quantity_available: Number(e.target.value) })}
                className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">அலகு / Unit</label>
              <select
                value={form.unit}
                onChange={(e) => setForm({ ...form, unit: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm bg-white"
              >
                {UNITS.map((u) => (
                  <option key={u} value={u}>
                    {u}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">விலை (₹ per unit)</label>
              <input
                type="number"
                required
                value={form.price_per_unit}
                onChange={(e) => setForm({ ...form, price_per_unit: Number(e.target.value) })}
                className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">குறைந்தபட்ச ஆர்டர் / Min Order</label>
              <input
                type="number"
                value={form.min_order}
                onChange={(e) => setForm({ ...form, min_order: Number(e.target.value) })}
                className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">தரம் / Product Grade</label>
              <input
                value={form.grade}
                onChange={(e) => setForm({ ...form, grade: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">அறுவடை தேதி / Harvest Date</label>
              <input
                type="date"
                value={form.harvest_date}
                onChange={(e) => setForm({ ...form, harvest_date: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">பண்ணை இடம் / Farm Location</label>
              <input
                value={form.farm_location}
                onChange={(e) => setForm({ ...form, farm_location: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">விநியோகம் / Delivery Mode</label>
              <select
                value={form.delivery_mode}
                onChange={(e) => setForm({ ...form, delivery_mode: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm bg-white"
              >
                <option value="Both">Delivery & Direct Pickup</option>
                <option value="Delivery">Delivery Only</option>
                <option value="Pickup">Direct Farm Pickup Only</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Image URL (Optional)</label>
              <input
                value={form.image_url}
                onChange={(e) => setForm({ ...form, image_url: e.target.value })}
                placeholder="https://..."
                className="w-full px-3 py-2 rounded-xl border border-gray-200 text-sm"
              />
            </div>

            <div className="md:col-span-3">
              <Button type="submit">
                <Plus className="w-4 h-4" />
                {lang === 'ta' ? 'வேளாண் மார்க்கெட்டில் பதிவேற்று' : 'Publish to Velaan Market'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Existing Listings */}
      <Card>
        <CardHeader>
          <h2 className="text-base font-bold">
            {lang === 'ta' ? 'உங்கள் தற்போதைய பட்டியல்' : 'Your Active Listings'} ({products.length})
          </h2>
        </CardHeader>
        <CardContent className="space-y-3">
          {products.map((p) => (
            <div
              key={p.id}
              className="p-4 rounded-2xl border border-emerald-100 bg-[#F8FAF7] flex flex-col sm:flex-row sm:items-center justify-between gap-4"
            >
              <div className="flex items-center gap-3">
                <img src={p.image_url} alt={p.name_en} className="w-14 h-14 rounded-xl object-cover" />
                <div>
                  <p className="font-bold text-sm text-[#1F2937]">
                    {p.name_ta} ({p.name_en})
                  </p>
                  <p className="text-xs text-[#6B7280]">
                    {p.category_name_ta} • {p.farm_location}
                  </p>
                </div>
              </div>

              {editingId === p.id ? (
                <div className="flex flex-wrap items-center gap-2">
                  <input
                    type="number"
                    value={editPrice}
                    onChange={(e) => setEditPrice(Number(e.target.value))}
                    className="w-24 px-2 py-1 rounded-lg border text-sm"
                    placeholder="Price"
                  />
                  <input
                    type="number"
                    value={editQty}
                    onChange={(e) => setEditQty(Number(e.target.value))}
                    className="w-24 px-2 py-1 rounded-lg border text-sm"
                    placeholder="Stock"
                  />
                  <Button size="sm" onClick={() => handleSaveEdit(p.id)}>
                    Save
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => setEditingId(null)}>
                    Cancel
                  </Button>
                </div>
              ) : (
                <div className="flex flex-wrap items-center gap-3">
                  <Badge variant="green">
                    ₹{p.price_per_unit} / {p.unit}
                  </Badge>
                  <Badge variant={p.quantity_available > 0 ? 'lime' : 'red'}>
                    Stock: {p.quantity_available}
                  </Badge>
                  <button
                    onClick={() => {
                      setEditingId(p.id);
                      setEditPrice(p.price_per_unit);
                      setEditQty(p.quantity_available);
                    }}
                    className="p-2 rounded-lg hover:bg-emerald-100 text-[#166534] cursor-pointer"
                    title="Edit"
                  >
                    <Edit3 className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => handleDelete(p.id)}
                    className="p-2 rounded-lg hover:bg-red-100 text-red-600 cursor-pointer"
                    title="Delete"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              )}
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
};
