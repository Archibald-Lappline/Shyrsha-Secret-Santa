import React from 'react';
import { MotionConfig } from 'motion/react';
import { AuthScreen } from './components/AuthScreen';
import { Toast } from './components/Toast';
import { Workspace } from './components/Workspace';
import { ExchangeProvider, useExchange } from './context/ExchangeContext';

const AppRouter: React.FC = () => {
  const { booting, currentUser, t, toastMessage } = useExchange();
  if (booting) {
    return (
      <div className="min-h-dvh flex flex-col items-center justify-center gap-3 text-sm text-[#56635E]" role="status">
        <span className="w-7 h-7 rounded-full border-2 border-[#E3DFD6] border-t-[#11342A] animate-spin" />
        {t('loadingLabel')}
      </div>
    );
  }
  if (currentUser) return <Workspace />;
  return (
    <>
      <AuthScreen />
      <Toast message={toastMessage} />
    </>
  );
};

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <ExchangeProvider>
        <AppRouter />
      </ExchangeProvider>
    </MotionConfig>
  );
}
