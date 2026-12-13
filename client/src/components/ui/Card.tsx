import React from 'react';

interface CardProps {
  children: React.ReactNode;
  className?: string;
  header?: React.ReactNode;
  title?: string;
  subtitle?: string;
  action?: React.ReactNode;
}

export const Card: React.FC<CardProps> = ({
  children,
  className = '',
  header,
  title,
  subtitle,
  action,
}) => {
  return (
    <div
      className={`rounded-xl border border-outline-variant bg-surface-container-lowest shadow-[0_1px_8px_rgba(23,48,79,0.04)] dark:shadow-[0_1px_8px_rgba(0,0,0,0.35)] overflow-hidden transition-all ${className}`}
    >
      {(header || title) && (
        <div className="flex items-center justify-between border-b border-outline-variant/60 px-5 py-4">
          {header ? (
            header
          ) : (
            <div>
              {title && (
                <h3 className="font-headline-md text-headline-md text-on-surface font-semibold">
                  {title}
                </h3>
              )}
              {subtitle && (
                <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">
                  {subtitle}
                </p>
              )}
            </div>
          )}
          {action && <div className="flex items-center gap-2">{action}</div>}
        </div>
      )}
      <div className="p-5">{children}</div>
    </div>
  );
};

