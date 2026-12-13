import React from 'react';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'destructive' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
  icon?: string; // Material symbol name
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = 'primary',
  size = 'md',
  loading = false,
  icon,
  className = '',
  disabled,
  ...props
}) => {
  const baseStyles =
    'inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-all focus:outline-none disabled:opacity-50 disabled:pointer-events-none select-none cursor-pointer';

  const sizeStyles = {
    sm: 'h-8 px-2.5 text-label-sm',
    md: 'h-10 px-4 text-label-md',
    lg: 'h-11 px-5 text-body-md',
  };

  const variantStyles = {
    primary:
      'bg-secondary text-on-secondary hover:bg-on-secondary-container active:opacity-90 shadow-sm border border-secondary/20',
    secondary:
      'bg-surface-container text-primary hover:bg-surface-variant active:opacity-90 border border-outline-variant/40',
    outline:
      'bg-surface-container-lowest text-on-surface border border-outline-variant hover:bg-surface-container-low active:bg-surface-container',
    destructive:
      'bg-error text-on-error hover:opacity-95 active:opacity-90 border border-error/20',
    ghost:
      'text-on-surface hover:bg-surface-container-low active:bg-surface-container',
  };

  return (
    <button
      className={`${baseStyles} ${sizeStyles[size]} ${variantStyles[variant]} ${className}`}
      disabled={disabled || loading}
      {...props}
    >
      {loading ? (
        <span className="material-symbols-outlined animate-spin text-[18px]">progress_activity</span>
      ) : icon ? (
        <span className="material-symbols-outlined text-[18px]">{icon}</span>
      ) : null}
      {children}
    </button>
  );
};

