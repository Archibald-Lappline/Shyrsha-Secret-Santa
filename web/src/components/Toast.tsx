import React from 'react';
import { AnimatePresence, motion } from 'motion/react';

export const Toast: React.FC<{ message: string | null; withNav?: boolean }> = ({ message, withNav = false }) => (
  <div
    aria-live="polite"
    className={`fixed z-[70] left-4 right-4 sm:left-auto sm:right-6 flex justify-center sm:justify-end pointer-events-none ${
      withNav ? 'bottom-[calc(76px+env(safe-area-inset-bottom))] lg:bottom-6' : 'bottom-[calc(1.5rem+env(safe-area-inset-bottom))]'
    }`}
  >
    <AnimatePresence>
      {message && (
        <motion.div
          key={message}
          role="status"
          initial={{ opacity: 0, y: 16, scale: 0.96 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: 8, scale: 0.98 }}
          transition={{ type: 'spring', damping: 26, stiffness: 380 }}
          className="pointer-events-auto max-w-md px-4 py-3 rounded-xl bg-[#11342A] text-[#F7F5F0] text-sm font-medium shadow-lg border border-[#1B4B3D]"
        >
          {message}
        </motion.div>
      )}
    </AnimatePresence>
  </div>
);
