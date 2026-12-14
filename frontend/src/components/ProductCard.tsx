import React from 'react';
import { MapPin, User as UserIcon, ShoppingBag } from 'lucide-react';
import type { Product } from '../types';
import { useLanguage } from '../contexts/LanguageContext';
import { t, UNIT_LABELS } from '../utils/translations';
import { Badge } from './ui/Badge';
import { Button } from './ui/Button';

interface ProductCardProps {
  product: Product;
  onBuyClick: (product: Product) => void;
}

export const ProductCard: React.FC<ProductCardProps> = ({ product, onBuyClick }) => {
  const { lang } = useLanguage();
  const dict = t(lang);
  const inStock = product.quantity_available > 0;
  const unitLabel = UNIT_LABELS[product.unit]?.[lang] || product.unit;

  return (
    <div className="group bg-white rounded-2xl border border-emerald-100 overflow-hidden shadow-sm hover:shadow-lg transition-all flex flex-col">
      <div className="relative h-48 overflow-hidden bg-emerald-50">
        <img
          src={product.image_url}
          alt={`${product.name_ta} (${product.name_en})`}
          className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
          loading="lazy"
        />
        <div className="absolute top-3 left-3">
          <Badge variant={inStock ? 'green' : 'red'}>
            {inStock ? dict.market.inStock : dict.market.outOfStock}
          </Badge>
        </div>
        {product.grade && (
          <div className="absolute top-3 right-3">
            <Badge variant="lime">{product.grade}</Badge>
          </div>
        )}
      </div>

      <div className="p-4 flex-1 flex flex-col justify-between gap-3">
        <div>
          <p className="text-xs font-medium text-[#166534] mb-1">
            {lang === 'ta'
              ? `${product.category_name_ta} (${product.category_name_en})`
              : `${product.category_name_en} (${product.category_name_ta})`}
          </p>
          <h3 className="text-base font-bold text-[#1F2937] leading-snug">
            {product.name_ta}{' '}
            <span className="text-sm font-semibold text-[#6B7280]">({product.name_en})</span>
          </h3>
          <p className="text-xs text-[#6B7280] mt-1.5 line-clamp-2">
            {lang === 'ta'
              ? product.description_ta || product.description_en
              : product.description_en || product.description_ta}
          </p>
        </div>

        <div className="space-y-2 pt-2 border-t border-gray-100">
          <div className="flex items-baseline justify-between">
            <div>
              <span className="text-xl font-extrabold text-[#166534]">
                ₹{product.price_per_unit}
              </span>
              <span className="text-xs text-[#6B7280]"> / {unitLabel}</span>
            </div>
            <span className="text-xs font-semibold text-[#1F2937]">
              {dict.market.stock}: {product.quantity_available} {unitLabel}
            </span>
          </div>

          <div className="flex items-center justify-between text-xs text-[#6B7280] gap-2">
            <span className="inline-flex items-center gap-1 truncate">
              <UserIcon className="w-3.5 h-3.5 text-[#22C55E] shrink-0" />
              {product.farmer_name}
            </span>
            <span className="inline-flex items-center gap-1 truncate">
              <MapPin className="w-3.5 h-3.5 text-[#22C55E] shrink-0" />
              {product.farm_location}
            </span>
          </div>

          <Button
            variant={inStock ? 'primary' : 'outline'}
            className="w-full mt-2"
            disabled={!inStock}
            onClick={() => onBuyClick(product)}
          >
            <ShoppingBag className="w-4 h-4" />
            {dict.market.buyNow}
          </Button>
        </div>
      </div>
    </div>
  );
};
