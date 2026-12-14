import React from 'react';

type BadgeVariant = 'green' | 'lime' | 'amber' | 'red' | 'gray' | 'blue';

const VARIANT_CLASSES: Record<BadgeVariant, string> = {
  green: 'bg-emerald-50 text-[#166534] border-emerald-200',
  lime: 'bg-lime-100 text-lime-900 border-lime-300',
  amber: 'bg-amber-50 text-amber-800 border-amber-200',
  red: 'bg-red-50 text-red-700 border-red-200',
  gray: 'bg-gray-100 text-gray-700 border-gray-200',
  blue: 'bg-sky-50 text-sky-800 border-sky-200',
};

export const Badge: React.FC<{
  variant?: BadgeVariant;
  className?: string;
  children: React.ReactNode;
}> = ({ variant = 'green', className = '', children }) => (
  <span
    className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${VARIANT_CLASSES[variant]} ${className}`}
  >
    {children}
  </span>
);
