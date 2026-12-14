export type Language = 'ta' | 'en';

export type UserRole = 'farmer' | 'buyer';

export interface User {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  phone: string;
  preferred_lang: Language;
  created_at: string;
}

export interface FarmDetails {
  id: string;
  user_id?: string;
  farm_name: string;
  location: string;
  district: string;
  state: string;
  soil_type: string;
  soil_ph: number;
  land_size_acres: number;
  primary_crops: string;
  irrigation_type: string;
}

export interface Category {
  id: string;
  slug: string;
  name_ta: string;
  name_en: string;
  sort_order: number;
}

export interface Product {
  id: string;
  farmer_id: string;
  category_id: string;
  category_slug?: string;
  category_name_ta?: string;
  category_name_en?: string;
  farmer_name?: string;
  farmer_phone?: string;
  name_ta: string;
  name_en: string;
  description_ta: string;
  description_en: string;
  image_url: string;
  quantity_available: number;
  unit: string;
  price_per_unit: number;
  min_order: number;
  grade: string;
  harvest_date: string;
  farm_location: string;
  delivery_mode: string;
  is_active: number;
  created_at: string;
}

export type OrderStatus =
  | 'Pending'
  | 'Confirmed'
  | 'Preparing'
  | 'Ready for Pickup'
  | 'Shipped'
  | 'Delivered'
  | 'Cancelled';

export interface OrderItem {
  id: string;
  order_id?: string;
  product_id: string;
  farmer_id?: string;
  quantity: number;
  unit_price: number;
  subtotal: number;
  name_ta: string;
  name_en: string;
  unit: string;
  image_url: string;
  farmer_name: string;
}

export interface Order {
  id: string;
  buyer_id?: string;
  buyer_name?: string;
  buyer_phone?: string;
  total_amount: number;
  status: OrderStatus;
  delivery_address: string;
  delivery_mode: string;
  notes: string;
  created_at: string;
  items: OrderItem[];
}

export interface DiseaseScan {
  id: string;
  crop_name: string;
  image_name: string;
  predicted_disease: string;
  confidence: number;
  confidence_note?: string;
  model_backend?: string;
  is_demo: number | boolean;
  symptoms: string;
  recommendations: string;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  title_ta: string;
  title_en: string;
  message_ta: string;
  message_en: string;
  type: string;
  is_read: number;
  created_at: string;
}
