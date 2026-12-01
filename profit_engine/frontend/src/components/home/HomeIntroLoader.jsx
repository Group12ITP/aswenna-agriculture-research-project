import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

// Session-level in-memory flag so it only runs once per app load
let hasShownIntroInSession = false;

export default function HomeIntroLoader({ onComplete }) {
  __useUiLocale();
  const [visible, setVisible] = useState(() => !hasShownIntroInSession);

  useEffect(() => {
    if (hasShownIntroInSession) {
      if (onComplete) onComplete();
      return;
    }

    hasShownIntroInSession = true;

    // Auto-dismiss after 1.35 seconds
    const timer = setTimeout(() => {
      setVisible(false);
      if (onComplete) onComplete();
    }, 1350);

    return () => clearTimeout(timer);
  }, [onComplete]);

  const handleSkip = () => {
    setVisible(false);
    if (onComplete) onComplete();
  };

  return (
    <AnimatePresence>
      {__uiTranslate(visible && (
        <motion.div
          initial={{ opacity: 1 }}
          exit={{ opacity: 0, filter: 'blur(10px)' }}
          transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
          onClick={handleSkip}
          style={{
            position: 'fixed',
            inset: 0,
            zIndex: 9999,
            background: '#071912',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: 'pointer'
          }}
          role="dialog"
          aria-label={__uiTranslate("Loading Aswenna")}
        >
          {/* Animated Leaf Unfurl SVG */}
          <motion.svg
            width="90"
            height="90"
            viewBox="0 0 100 100"
            initial={{ scale: 0.8, rotate: -20, opacity: 0 }}
            animate={{ scale: 1, rotate: 0, opacity: 1 }}
            transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
          >
            <motion.path
              d="M 50 85 C 30 70 20 40 50 15 C 80 40 70 70 50 85 Z"
              fill="url(#leafGrad)"
              stroke="#a3e635"
              strokeWidth="2"
              initial={{ pathLength: 0 }}
              animate={{ pathLength: 1 }}
              transition={{ duration: 0.9, ease: 'easeInOut' }}
            />
            {/* Center leaf vein */}
            <motion.path
              d="M 50 85 Q 50 50 50 20"
              stroke="#a3e635"
              strokeWidth="2"
              strokeLinecap="round"
              initial={{ pathLength: 0 }}
              animate={{ pathLength: 1 }}
              transition={{ duration: 0.7, delay: 0.2, ease: 'easeOut' }}
            />
            <defs>
              <linearGradient id="leafGrad" x1="0" y1="1" x2="0" y2="0">
                <stop offset="0%" stopColor="#064e3b" />
                <stop offset="60%" stopColor="#10b981" />
                <stop offset="100%" stopColor="#a3e635" />
              </linearGradient>
            </defs>
          </motion.svg>

          {/* Brand Name & Sinhala Word */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.3 }}
            style={{ textAlign: 'center', marginTop: 14 }}
          >
            <span style={{ fontFamily: 'var(--font-heading, "Outfit")', fontSize: 24, fontWeight: 800, color: '#ffffff', letterSpacing: -0.5 }}>{__uiTranslate(" Aswenna ")}<span style={{ color: '#10b981' }}>{__uiTranslate("අස්වැන්න")}</span>
            </span>
            <div style={{ fontSize: 11, color: '#94a3b8', letterSpacing: 1.5, textTransform: 'uppercase', marginTop: 4 }}>{__uiTranslate(" Agricultural Intelligence ")}</div>
          </motion.div>

          <span style={{ position: 'absolute', bottom: 32, fontSize: 11, color: '#64748b' }}>{__uiTranslate(" Click anywhere to skip ")}</span>
        </motion.div>
      ))}
    </AnimatePresence>
  );
}
