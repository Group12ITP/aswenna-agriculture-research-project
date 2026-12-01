import React, { useEffect, useRef } from 'react';
import Lenis from 'lenis';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import '../styles/home.css';

import HomeNavbar from '../components/home/HomeNavbar';
import HomeHero from '../components/home/HomeHero';
import LiveTickerStrip from '../components/home/LiveTickerStrip';
import FieldToMarketStory from '../components/home/FieldToMarketStory';
import BentoFeatures from '../components/home/BentoFeatures';
import HowItWorks from '../components/home/HowItWorks';
import TrustIntelligence from '../components/home/TrustIntelligence';
import SriLankaMapTeaser from '../components/home/SriLankaMapTeaser';
import FinalCta from '../components/home/FinalCta';
import HomeFooter from '../components/home/HomeFooter';
import HomeIntroLoader from '../components/home/HomeIntroLoader';

// Register GSAP plugins
gsap.registerPlugin(ScrollTrigger);

export default function HomePage({ onNavigateTab }) {
  const lenisRef = useRef(null);

  // Initialize Lenis smooth scroll
  useEffect(() => {
    // Check prefers-reduced-motion
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      return;
    }

    const lenis = new Lenis({
      duration: 1.2,
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
      orientation: 'vertical',
      gestureOrientation: 'vertical',
      smoothWheel: true,
      wheelMultiplier: 0.95
    });

    lenisRef.current = lenis;

    // Sync Lenis scroll with GSAP ScrollTrigger
    lenis.on('scroll', ScrollTrigger.update);

    gsap.ticker.add((time) => {
      lenis.raf(time * 1000);
    });

    gsap.ticker.lagSmoothing(0);

    return () => {
      lenis.destroy();
      gsap.ticker.remove((time) => lenis.raf(time * 1000));
    };
  }, []);

  return (
    <div className="aswenna-home-root">
      {/* 0. Introductory Unfurl Loader (First visit per session only) */}
      <HomeIntroLoader />

      {/* Subtle Grain Overlay Texture */}
      <div className="home-grain-overlay" aria-hidden="true" />

      {/* 1. Glassmorphism Sticky Transparent Navbar */}
      <HomeNavbar onNavigateTab={onNavigateTab} />

      {/* 2. Cinematic Full Viewport Hero */}
      <HomeHero onNavigateTab={onNavigateTab} />

      {/* 3. Live Marquee Ticker Strip */}
      <LiveTickerStrip />

      {/* 4. "From Field to Market" Scroll Story */}
      <FieldToMarketStory onNavigateTab={onNavigateTab} />

      {/* 5. Asymmetric Bento Grid Features */}
      <BentoFeatures onNavigateTab={onNavigateTab} />

      {/* 6. "How It Works" 3-Step Horizontal Timeline */}
      <HowItWorks onNavigateTab={onNavigateTab} />

      {/* 7. Trust & Intelligence Section */}
      <TrustIntelligence onNavigateTab={onNavigateTab} />

      {/* 8. Interactive Sri Lanka Agrarian Map Teaser */}
      <SriLankaMapTeaser onNavigateTab={onNavigateTab} />

      {/* 9. Final Emotional High-Conversion CTA */}
      <FinalCta onNavigateTab={onNavigateTab} />

      {/* 10. Comprehensive Ground-Truth Footer */}
      <HomeFooter onNavigateTab={onNavigateTab} />
    </div>
  );
}
