import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { ArrowRight, Play, Sparkles, Sprout, BarChart3, Truck, ShieldCheck, ChevronDown } from 'lucide-react';
import { HOME_MEDIA } from '../../data/homeMedia';
import HeroParticles from './HeroParticles';
import HeroLeaf3D from './HeroLeaf3D';
import HeroVideoModal from './HeroVideoModal';

export default function HomeHero({ onNavigateTab }) {
  const { locale } = __useUiLocale();
  const [videoModalOpen, setVideoModalOpen] = useState(false);
  const [mousePos, setMousePos] = useState({ x: 0, y: 0 });
  const [isMobile, setIsMobile] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(false);
  const heroRef = useRef(null);

  useEffect(() => {
    // Detect mobile viewport and reduced motion
    const checkViewport = () => {
      setIsMobile(window.innerWidth < 768);
    };
    const checkMotion = () => {
      setReducedMotion(window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    };

    checkViewport();
    checkMotion();
    window.addEventListener('resize', checkViewport);
    return () => window.removeEventListener('resize', checkViewport);
  }, []);

  // Gentle parallax calculation on mouse move
  const handleMouseMove = (e) => {
    if (reducedMotion || isMobile || !heroRef.current) return;
    const { clientX, clientY } = e;
    const { innerWidth, innerHeight } = window;
    const x = (clientX / innerWidth - 0.5) * 20; // max 20px tilt
    const y = (clientY / innerHeight - 0.5) * 20;
    setMousePos({ x, y });
  };

  const headlineWords = locale === 'si' ? [
    { text: 'වඩා හොඳ අස්වැන්නකට', highlight: true },
    { text: 'නිවැරදි තීරණ.', highlight: false },
  ] : locale === 'ta' ? [
    { text: 'சிறந்த அறுவடைக்கு', highlight: true },
    { text: 'சரியான முடிவுகள்.', highlight: false },
  ] : [
    { text: 'Smart', highlight: true },
    { text: 'decisions', highlight: false },
    { text: 'for', highlight: false },
    { text: 'better', highlight: true },
    { text: 'harvests.', highlight: false }
  ];

  return (
    <section 
      ref={heroRef}
      className="home-hero-wrap"
      onMouseMove={handleMouseMove}
    >
      {/* 1. Video & Fallback Background Layer */}
      <div className="home-hero-media-layer">
        {__uiTranslate(!reducedMotion ? (
          <video
            className="home-hero-video"
            autoPlay
            muted
            loop
            playsInline
            poster={isMobile ? HOME_MEDIA.hero.posterMobile : HOME_MEDIA.hero.poster}
          >
            <source 
              src={isMobile ? HOME_MEDIA.hero.videoMobile : HOME_MEDIA.hero.video} 
              type="video/mp4" 
            />
            {/* Fallback to desktop video if mobile video is not ready */}
            <source src={HOME_MEDIA.hero.video} type="video/mp4" />
          </video>
        ) : (
          <img
            src={isMobile ? HOME_MEDIA.hero.posterMobile : HOME_MEDIA.hero.poster}
            alt={__uiTranslate(HOME_MEDIA.hero.alt)}
            className="home-hero-poster-fallback"
          />
        ))}
        <div className="home-hero-gradient-overlay" />
        <div className="home-hero-radial-vignette" />
      </div>

      {/* 2. Ambient Particles & 3D Leaf Accent */}
      <HeroParticles />
      <HeroLeaf3D />

      {/* 3. Central Hero Content */}
      <div className="home-hero-content">
        {/* Top Tag & Sinhala Calligraphy */}
        <motion.div
          initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
          style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6 }}
        >
          <div className="home-hero-badge-pill">
            <Sparkles size={13} />
            <span>{__uiTranslate("Sri Lanka National Agricultural DSS")}</span>
          </div>
          <span className="home-sinhala-calligraphy home-hero-sinhala-sup">{__uiTranslate(" අස්වැන්න ")}</span>
        </motion.div>

        {/* Word-by-Word Reveal Headline */}
        <h1 className="home-heading-display home-hero-title">
          {__uiTranslate(headlineWords.map((w, index) => (
            <motion.span
              key={index}
              initial={{ opacity: 0, y: 24, filter: 'blur(8px)' }}
              animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
              transition={{
                duration: 0.7,
                delay: 0.15 + index * 0.09,
                ease: [0.22, 1, 0.36, 1]
              }}
              className={w.highlight ? 'home-emerald-gradient-text' : ''}
              style={{ display: 'inline-block', marginRight: '0.28em' }}
            >
              {__uiTranslate(w.text)}
            </motion.span>
          )))}
        </h1>

        {/* Sub-headline */}
        <motion.p
          className="home-hero-subtitle"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.55, ease: [0.22, 1, 0.36, 1] }}
        >{__uiTranslate(" Predict cultivation costs, forecast market prices and find the most profitable way to sell, powered by 10+ years of Department of Agriculture & Central Bank data. ")}</motion.p>

        {/* Two CTAs */}
        <motion.div
          className="home-hero-cta-group"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.7, ease: [0.22, 1, 0.36, 1] }}
        >
          <button
            type="button"
            className="home-btn-primary"
            style={{ fontSize: '15px', padding: '14px 32px' }}
            onClick={() => onNavigateTab('calculator')}
          >
            <span>{__uiTranslate("Calculate my profit")}</span>
            <ArrowRight size={17} />
          </button>

          <button
            type="button"
            className="home-btn-ghost"
            style={{ fontSize: '15px', padding: '14px 28px' }}
            onClick={() => setVideoModalOpen(true)}
          >
            <Play size={16} fill="currentColor" />
            <span>{__uiTranslate("Watch how it works")}</span>
          </button>
        </motion.div>

        {/* Floating Glass Stat Chips with Mouse Parallax */}
        <motion.div
          className="home-hero-stats-row"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 1, delay: 0.9 }}
          style={{
            transform: `translate3d(${mousePos.x * 0.4}px, ${mousePos.y * 0.4}px, 0)`
          }}
        >
          <div className="home-stat-chip">
            <Sprout size={14} color="#10b981" />
            <span>{__uiTranslate("23 crops")}</span>
          </div>
          <div className="home-stat-chip">
            <BarChart3 size={14} color="#38bdf8" />
            <span>{__uiTranslate("32 vegetables tracked")}</span>
          </div>
          <div className="home-stat-chip">
            <Truck size={14} color="#f59e0b" />
            <span>{__uiTranslate("14 economic centres")}</span>
          </div>
          <div className="home-stat-chip">
            <ShieldCheck size={14} color="#a3e635" />
            <span>{__uiTranslate("80% prediction bands")}</span>
          </div>
        </motion.div>
      </div>

      {/* 4. Animated Scroll Cue */}
      <div 
        className="home-scroll-cue"
        onClick={() => {
          const el = document.getElementById('ticker-section');
          if (el) el.scrollIntoView({ behavior: 'smooth' });
        }}
      >
        <div className="home-mouse-icon">
          <div className="home-mouse-dot" />
        </div>
        <span>{__uiTranslate("Explore Platform")}</span>
      </div>

      {/* 5. Video Explainer Modal */}
      <HeroVideoModal
        isOpen={videoModalOpen}
        onClose={() => setVideoModalOpen(false)}
        onLaunchCalculator={() => onNavigateTab('calculator')}
      />
    </section>
  );
}
