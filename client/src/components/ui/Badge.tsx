import React from 'react';

export type BadgeVariant =
  | 'approved'
  | 'pending'
  | 'rejected'
  | 'contributor'
  | 'reader'
  | 'admin'
  | 'enclave'
  | 'neutral'
  | 'plane';

interface BadgeProps {
  variant?: BadgeVariant;
  children: React.ReactNode;
  icon?: string;
  pulse?: boolean;
  className?: string;
}

export const Badge: React.FC<BadgeProps> = ({
  variant = 'neutral',
  children,
  icon,
  pulse = false,
  className = '',
}) => {
  const baseStyles =
    'inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full font-medium text-label-sm border select-none whitespace-nowrap';

  const variantStyles: Record<BadgeVariant, string> = {
    approved:
      'bg-secondary-fixed/30 text-on-secondary-fixed-variant border-secondary/30 dark:bg-secondary-container/40 dark:text-secondary-fixed dark:border-secondary/30',
    pending:
      'bg-tertiary-fixed/40 text-on-tertiary-fixed-variant border-tertiary-container/30 dark:bg-tertiary-container/30 dark:text-tertiary-fixed',
    rejected:
      'bg-error-container/40 text-error border-error/30 dark:bg-error-container/30 dark:text-error',
    contributor:
      'bg-secondary-fixed/40 text-on-secondary-fixed-variant border-secondary/20',
    reader:
      'bg-surface-container border-outline-variant text-on-surface-variant',
    admin:
      'bg-primary-container text-on-primary border-primary/40 dark:bg-surface-container-high dark:text-on-surface',
    enclave:
      'bg-secondary-container/30 border-secondary/30 text-on-secondary-container',
    plane:
      'bg-surface-container-low text-on-surface-variant border-outline-variant/60 font-mono text-[11px]',
    neutral:
      'bg-surface-container text-on-surface-variant border-outline-variant',
  };

  return (
    <span className={`${baseStyles} ${variantStyles[variant]} ${className}`}>
      {pulse && (
        <span className="w-1.5 h-1.5 rounded-full bg-secondary-fixed animate-pulse" />
      )}
      {icon && (
        <span className="material-symbols-outlined text-[14px]">{icon}</span>
      )}
      <span>{children}</span>
    </span>
  );
};

