import React from 'react';

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  icon?: string;
}

export const Input: React.FC<InputProps> = ({
  label,
  error,
  icon,
  className = '',
  id,
  ...props
}) => {
  const inputId = id || (label ? label.toLowerCase().replace(/\s+/g, '-') : undefined);

  return (
    <div className="flex flex-col gap-1.5 w-full">
      {label && (
        <label htmlFor={inputId} className="font-label-md text-label-md text-on-surface font-medium">
          {label}
        </label>
      )}
      <div className="relative flex items-center w-full">
        {icon && (
          <span className="material-symbols-outlined absolute left-3.5 text-outline text-[18px] pointer-events-none">
            {icon}
          </span>
        )}
        <input
          id={inputId}
          className={`w-full h-10 rounded-lg border bg-surface-container-lowest text-on-surface font-body-md text-body-md transition-colors placeholder:text-outline focus:outline-none focus:border-secondary ${
            icon ? 'pl-10 pr-3.5' : 'px-3.5'
          } ${
            error
              ? 'border-error bg-error-container/20 focus:border-error'
              : 'border-outline-variant hover:border-outline'
          } ${className}`}
          {...props}
        />
      </div>
      {error && (
        <span className="font-label-sm text-label-sm text-error font-medium flex items-center gap-1">
          <span className="material-symbols-outlined text-[14px]">error</span>
          {error}
        </span>
      )}
    </div>
  );
};

