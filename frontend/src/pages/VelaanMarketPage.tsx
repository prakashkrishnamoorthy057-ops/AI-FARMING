import React, { useEffect, useState, useCallback } from 'react';
import { Search, MapPin, SlidersHorizontal, X, ShoppingBag } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';
import type { Category, Product } from '../types';
import { useLanguage } from '../contexts/LanguageContext';
import { useAuth } from '../contexts/AuthContext';
import { useToast } from '../contexts/ToastContext';
import { t, UNIT_LABELS } from '../utils/translations';
import { ProductCard } from '../components/ProductCard';
import { Button } from '../components/ui/Button';

export const VelaanMarketPage: React.FC = () => {
  const { lang } = useLanguage();
  const { user } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const dict = t(lang);

  const [categories, setCategories] = useState<Category[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [locationFilter, setLocationFilter] = useState('');
  const [maxPrice, setMaxPrice] = useState('');

  // Order Modal state
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);
  const [qty, setQty] = useState<number>(1);
  const [deliveryAddress, setDeliveryAddress] = useState('');
  const [deliveryMode, setDeliveryMode] = useState('Delivery');
  const [placingOrder, setPlacingOrder] = useState(false);

  useEffect(() => {
    api.get('/categories').then((res) => setCategories(res.data.categories || []));
  }, []);

  const fetchProducts = useCallback(() => {
    setLoading(true);
    api
      .get('/products', {
        params: {
          q: search || undefined,
          category: selectedCategory !== 'all' ? selectedCategory : undefined,
          location: locationFilter || undefined,
          max_price: maxPrice ? Number(maxPrice) : undefined,
        },
      })
      .then((res) => setProducts(res.data.products || []))
      .finally(() => setLoading(false));
  }, [search, selectedCategory, locationFilter, maxPrice]);

  useEffect(() => {
    const timer = setTimeout(fetchProducts, 200);
    return () => clearTimeout(timer);
  }, [fetchProducts]);

  const openBuyModal = (product: Product) => {
    setSelectedProduct(product);
    setQty(product.min_order || 1);
  };

  const handlePlaceOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProduct) return;
    if (!user) {
      showToast(lang === 'ta' ? 'ஆர்டர் செய்ய உள்நுழையவும்' : 'Please login to place an order', 'info');
      navigate('/login');
      return;
    }
    if (qty > selectedProduct.quantity_available) {
      showToast(
        lang === 'ta' ? 'இருப்பு அளவை விட அதிகமாக ஆர்டர் செய்ய முடியாது' : 'Quantity exceeds available stock',
        'error'
      );
      return;
    }
    setPlacingOrder(true);
    try {
      const res = await api.post('/orders', {
        items: [{ product_id: selectedProduct.id, quantity: qty }],
        delivery_address: deliveryAddress || 'Direct Farm Pickup / Local Address',
        delivery_mode: deliveryMode,
      });
      showToast(
        lang === 'ta'
          ? `ஆர்டர் #${res.data.order_id} வெற்றிகரமாக பதிவு செய்யப்பட்டது! (₹${res.data.total_amount})`
          : `Order #${res.data.order_id} placed successfully! (₹${res.data.total_amount})`,
        'success'
      );
      setSelectedProduct(null);
      fetchProducts();
    } catch (err: any) {
      showToast(err?.response?.data?.error || 'Order failed', 'error');
    } finally {
      setPlacingOrder(false);
    }
  };

  const totalAmount = selectedProduct ? Math.round(qty * selectedProduct.price_per_unit * 100) / 100 : 0;

  return (
    <div className="space-y-6 animate-fade-in-up">
      {/* Header */}
      <div className="bg-white rounded-2xl border border-emerald-100 p-6 shadow-sm flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#166534]">{dict.market.title}</h1>
          <p className="text-sm text-[#6B7280] mt-1">{dict.market.subtitle}</p>
        </div>
        <Button variant="outline" onClick={() => navigate('/my-products')}>
          {dict.market.addProduct}
        </Button>
      </div>

      {/* Search & Filters */}
      <div className="bg-white rounded-2xl border border-emerald-100 p-4 space-y-4 shadow-sm">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div className="relative md:col-span-2">
            <Search className="w-4 h-4 text-gray-400 absolute left-3.5 top-3" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={dict.market.searchPlaceholder}
              className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-gray-200 text-sm focus:outline-none focus:border-[#166534]"
            />
          </div>
          <div className="relative">
            <MapPin className="w-4 h-4 text-gray-400 absolute left-3.5 top-3" />
            <input
              value={locationFilter}
              onChange={(e) => setLocationFilter(e.target.value)}
              placeholder={lang === 'ta' ? 'இடம் (Pollachi, Thanjavur...)' : 'Filter by location...'}
              className="w-full pl-10 pr-3 py-2.5 rounded-xl border border-gray-200 text-sm focus:outline-none focus:border-[#166534]"
            />
          </div>
          <div className="relative">
            <SlidersHorizontal className="w-4 h-4 text-gray-400 absolute left-3.5 top-3" />
            <input
              type="number"
              value={maxPrice}
              onChange={(e) => setMaxPrice(e.target.value)}
              placeholder={lang === 'ta' ? 'அதிகபட்ச விலை (₹)' : 'Max price (₹)'}
              className="w-full pl-10 pr-3 py-2.5 rounded-xl border border-gray-200 text-sm focus:outline-none focus:border-[#166534]"
            />
          </div>
        </div>

        {/* Category Chips */}
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setSelectedCategory('all')}
            className={`px-3.5 py-1.5 rounded-full text-xs font-bold cursor-pointer transition-colors ${
              selectedCategory === 'all'
                ? 'bg-[#166534] text-white'
                : 'bg-emerald-50 text-[#166534] hover:bg-emerald-100'
            }`}
          >
            {dict.market.allCategories}
          </button>
          {categories.map((cat) => (
            <button
              key={cat.id}
              onClick={() => setSelectedCategory(cat.slug)}
              className={`px-3.5 py-1.5 rounded-full text-xs font-bold cursor-pointer transition-colors ${
                selectedCategory === cat.slug
                  ? 'bg-[#166534] text-white'
                  : 'bg-[#F8FAF7] border border-emerald-100 text-[#1F2937] hover:bg-emerald-50'
              }`}
            >
              {lang === 'ta' ? `${cat.name_ta} (${cat.name_en})` : `${cat.name_en} (${cat.name_ta})`}
            </button>
          ))}
        </div>
      </div>

      {/* Product Grid */}
      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-80 bg-white rounded-2xl animate-pulse border border-emerald-100" />
          ))}
        </div>
      ) : products.length === 0 ? (
        <div className="bg-white rounded-2xl border border-emerald-100 p-12 text-center text-[#6B7280]">
          {lang === 'ta'
            ? 'தேடிய பொருட்கள் எதுவும் கிடைக்கவில்லை.'
            : 'No agricultural products matched your search criteria.'}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
          {products.map((p) => (
            <ProductCard key={p.id} product={p} onBuyClick={openBuyModal} />
          ))}
        </div>
      )}

      {/* Buy Now / Place Order Modal */}
      {selectedProduct && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl max-w-lg w-full p-6 space-y-5 shadow-2xl animate-fade-in-up">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="text-lg font-extrabold text-[#166534]">
                  {selectedProduct.name_ta} ({selectedProduct.name_en})
                </h2>
                <p className="text-xs text-[#6B7280]">
                  {dict.market.farmer}: {selectedProduct.farmer_name} • {selectedProduct.farm_location}
                </p>
              </div>
              <button
                onClick={() => setSelectedProduct(null)}
                className="p-1.5 rounded-lg hover:bg-gray-100 cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handlePlaceOrder} className="space-y-4">
              <div className="p-3.5 rounded-2xl bg-[#F8FAF7] border border-emerald-100 flex items-center justify-between text-sm">
                <span>
                  ₹{selectedProduct.price_per_unit} /{' '}
                  {UNIT_LABELS[selectedProduct.unit]?.[lang] || selectedProduct.unit}
                </span>
                <span className="font-bold text-[#166534]">
                  {dict.market.stock}: {selectedProduct.quantity_available}{' '}
                  {UNIT_LABELS[selectedProduct.unit]?.[lang] || selectedProduct.unit}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">
                    {dict.market.quantity} ({selectedProduct.unit})
                  </label>
                  <input
                    type="number"
                    min={selectedProduct.min_order}
                    max={selectedProduct.quantity_available}
                    step="0.5"
                    required
                    value={qty}
                    onChange={(e) => setQty(Math.max(0, Number(e.target.value)))}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-gray-200 text-sm font-bold"
                  />
                  <p className="text-[11px] text-[#6B7280] mt-1">
                    {dict.market.minOrder}: {selectedProduct.min_order} {selectedProduct.unit}
                  </p>
                </div>

                <div>
                  <label className="block text-xs font-semibold mb-1">{dict.market.deliveryMode}</label>
                  <select
                    value={deliveryMode}
                    onChange={(e) => setDeliveryMode(e.target.value)}
                    className="w-full px-3 py-2.5 rounded-xl border border-gray-200 text-sm bg-white"
                  >
                    <option value="Delivery">Home Delivery</option>
                    <option value="Pickup">Direct Farm Pickup</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold mb-1">{dict.market.deliveryAddress}</label>
                <textarea
                  rows={2}
                  value={deliveryAddress}
                  onChange={(e) => setDeliveryAddress(e.target.value)}
                  placeholder={lang === 'ta' ? 'உங்கள் முகவரியை உள்ளிடவும்...' : 'Enter delivery address...'}
                  className="w-full px-3.5 py-2 rounded-xl border border-gray-200 text-sm"
                />
              </div>

              <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200 flex items-center justify-between">
                <span className="text-sm font-bold text-[#166534]">{dict.market.totalPrice}:</span>
                <span className="text-2xl font-extrabold text-[#166534]">₹{totalAmount}</span>
              </div>

              <Button
                type="submit"
                size="lg"
                className="w-full"
                disabled={
                  placingOrder || qty < selectedProduct.min_order || qty > selectedProduct.quantity_available
                }
              >
                <ShoppingBag className="w-4 h-4" />
                {placingOrder ? 'Placing Order...' : dict.market.placeOrder}
              </Button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
