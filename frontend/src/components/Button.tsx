import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...classes: (string | boolean | undefined | null)[]) {
  return twMerge(clsx(...classes));
}

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'default' | 'destructive' | 'outline' | 'secondary' | 'ghost' | 'link';
  size?: 'sm' | 'default' | 'lg';
  href?: string;
}

const base = 'inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50';

const variants: Record<string, string> = {
  default: 'bg-primary text-white hover:bg-primary/[0.9] shadow-sm',
  destructive: 'bg-red-600 text-white hover:bg-red-700',
  outline: 'border border-gray-200 bg-white hover:bg-gray-50 text-gray-900',
  secondary: 'bg-gray-200 text-gray-900 hover:bg-gray-300',
  ghost: 'hover:bg-gray-100 text-gray-900',
  link: 'text-primary underline-offset-4 hover:underline',
};

const sizes: Record<string, string> = {
  sm: 'h-9 rounded-md px-3',
  default: 'h-10 px-4 py-2',
  lg: 'h-11 rounded-md px-8',
};

export function Button({ className, variant = 'default', size = 'default', href, ...props }: ButtonProps) {
  const Comp = href ? 'a' : 'button';
  const extra = href ? { href } : {};
  return (
    <Comp className={cn(base, variants[variant], sizes[size], className)} {...extra} {...(props as Record<string, any>)} />
  );
}
