import { Toaster } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';

export function Toast() {
  const { logout } = useAuth();
  return (
    <Toaster
      position="bottom-right"
      richColors
      closeButton
    />
  );
}
