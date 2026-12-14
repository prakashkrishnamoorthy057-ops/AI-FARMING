import React, { useEffect, useState, useCallback } from 'react';
import { ClipboardList } from 'lucide-react';
import { Link } from 'react-router-dom';
import api from '../services/api';
import type { Order, OrderStatus } from '../types';
import { useAuth } from '../contexts/AuthContext';
import { useLanguage } from '../contexts/LanguageContext';
import { useToast } from '../contexts/ToastContext';
import { t } from '../utils/translations';
import { Card, CardContent } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';

const ORDER_STATUSES: OrderStatus[] = [
  'Pending',
  'Confirmed',
  'Preparing',
  'Ready for Pickup',
  'Shipped',
  'Delivered',
  'Cancelled',
];

export const MyOrdersPage: React.FC = () => {
  const { user } = useAuth();
  const { lang } = useLanguage();
  const { showToast } = useToast();
  const dict = t(lang);

  const [scope, setScope] = useState<'buyer' | 'farmer'>(() =>
    user?.role === 'farmer' ? 'farmer' : 'buyer'
  );
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);

  const loadOrders = useCallback(() => {
    if (!user) return;
    setLoading(true);
    api
      .get('/orders', { params: { scope } })
      .then((res) => setOrders(res.data.orders || []))
      .finally(() => setLoading(false));
  }, [user, scope]);

  useEffect(() => {
    loadOrders();
  }, [loadOrders]);

  const handleStatusChange = async (orderId: string, status: OrderStatus) => {
    try {
      await api.patch(`/orders/${orderId}/status`, { status });
      showToast(`Order #${orderId} updated to ${status}`, 'success');
      loadOrders();
    } catch (err: any) {
      showToast(err?.response?.data?.error || 'Update failed', 'error');
    }
  };

  if (!user) {
    return (
      <Card>
        <CardContent className="p-10 text-center space-y-4">
          <ClipboardList className="w-10 h-10 text-[#166534] mx-auto" />
          <p className="text-sm text-[#6B7280]">
            {lang === 'ta' ? 'ஆர்டர்களைப் பார்க்க உள்நுழையவும்.' : 'Please login to view your orders.'}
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
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-extrabold text-[#166534]">
          {lang === 'ta' ? 'எனது ஆர்டர்கள்' : 'My Orders'}
        </h1>
        <div className="inline-flex rounded-xl bg-white border border-emerald-100 p-1">
          <button
            onClick={() => setScope('farmer')}
            className={`px-4 py-1.5 rounded-lg text-xs font-bold cursor-pointer ${
              scope === 'farmer' ? 'bg-[#166534] text-white' : 'text-[#166534]'
            }`}
          >
            {lang === 'ta' ? 'விற்பனை ஆர்டர்கள் (Farmer)' : 'Incoming Sales (Farmer)'}
          </button>
          <button
            onClick={() => setScope('buyer')}
            className={`px-4 py-1.5 rounded-lg text-xs font-bold cursor-pointer ${
              scope === 'buyer' ? 'bg-[#166534] text-white' : 'text-[#166534]'
            }`}
          >
            {lang === 'ta' ? 'வாங்கிய ஆர்டர்கள் (Buyer)' : 'My Purchases (Buyer)'}
          </button>
        </div>
      </div>

      {loading ? (
        <div className="h-40 bg-white rounded-2xl animate-pulse border border-emerald-100" />
      ) : orders.length === 0 ? (
        <Card>
          <CardContent className="p-10 text-center text-[#6B7280] text-sm">
            {lang === 'ta' ? 'ஆர்டர்கள் எதுவும் இல்லை.' : 'No orders found in this view.'}
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {orders.map((ord) => (
            <Card key={ord.id}>
              <CardContent className="p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 pb-3">
                  <div>
                    <p className="text-sm font-extrabold text-[#1F2937]">
                      Order #{ord.id} • ₹{ord.total_amount}
                    </p>
                    <p className="text-xs text-[#6B7280]">
                      {ord.delivery_mode} • {ord.delivery_address} • Buyer: {ord.buyer_name}
                    </p>
                  </div>
                  <div className="flex items-center gap-3">
                    <Badge
                      variant={
                        ord.status === 'Delivered'
                          ? 'green'
                          : ord.status === 'Cancelled'
                          ? 'red'
                          : 'lime'
                      }
                    >
                      {dict.status[ord.status] || ord.status}
                    </Badge>

                    {scope === 'farmer' && (
                      <select
                        value={ord.status}
                        onChange={(e) => handleStatusChange(ord.id, e.target.value as OrderStatus)}
                        className="px-2.5 py-1.5 rounded-lg border border-emerald-200 text-xs font-semibold bg-white"
                      >
                        {ORDER_STATUSES.map((st) => (
                          <option key={st} value={st}>
                            {dict.status[st]} ({st})
                          </option>
                        ))}
                      </select>
                    )}
                  </div>
                </div>

                <div className="space-y-2">
                  {ord.items.map((item) => (
                    <div key={item.id} className="flex items-center justify-between text-xs bg-[#F8FAF7] p-3 rounded-xl">
                      <div className="flex items-center gap-3">
                        <img src={item.image_url} alt={item.name_en} className="w-10 h-10 rounded-lg object-cover" />
                        <div>
                          <p className="font-bold text-[#1F2937]">
                            {item.name_ta} ({item.name_en})
                          </p>
                          <p className="text-[#6B7280]">
                            {item.quantity} {item.unit} × ₹{item.unit_price}
                          </p>
                        </div>
                      </div>
                      <span className="font-bold text-[#166534]">₹{item.subtotal}</span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
