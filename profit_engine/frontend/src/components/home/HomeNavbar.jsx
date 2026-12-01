import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useState, useEffect } from 'react';
import { ArrowRight, Sparkles, Sprout, BarChart3, Truck, Calculator } from 'lucide-react';
import aswennaLogoWhite from '../../images/aswenna-logo-white.png';
import LanguageSwitcher from '../../i18n/LanguageSwitcher';

export default function HomeNavbar({ onNavigateTab }) {
  __useUiLocale();
  const [isScrolled, setIsScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 40);
    };
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const scrollToSection = (id) => {
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth' });
    }
  };

  return (
    <header className={`home-nav-fixed ${isScrolled ? 'scrolled' : ''}`}>
      <div className="home-nav-container">
        {/* Brand Logo & Name */}
        <div 
          className="home-nav-brand"
          onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
          role="button"
          tabIndex={0}
        >
          <img 
            src={aswennaLogoWhite} 
            alt={__uiTranslate("Aswenna (අස්වැන්න)")} 
            className="home-nav-brand-img"
          />
          <div className="home-nav-brand-text">
            <span className="home-nav-brand-name">{__uiTranslate(" Aswenna ")}<span className="sinhala-pill">{__uiTranslate("අස්වැන්න")}</span>
            </span>
            <span className="home-nav-brand-sub">{__uiTranslate("Agricultural Intelligence")}</span>
          </div>
        </div>

        {/* Center Navigation Links */}
        <nav className="home-nav-links">
          <button 
            type="button" 
            className="home-nav-link-item"
            onClick={() => scrollToSection('story-section')}
          >{__uiTranslate(" Field to Market ")}</button>
          <button 
            type="button" 
            className="home-nav-link-item"
            onClick={() => scrollToSection('features-section')}
          >{__uiTranslate(" AI Engines ")}</button>
          <button 
            type="button" 
            className="home-nav-link-item"
            onClick={() => scrollToSection('how-it-works-section')}
          >{__uiTranslate(" How It Works ")}</button>
          <button 
            type="button" 
            className="home-nav-link-item"
            onClick={() => scrollToSection('trust-section')}
          >{__uiTranslate(" Research Data ")}</button>
          <button 
            type="button" 
            className="home-nav-link-item"
            onClick={() => scrollToSection('districts-section')}
          >{__uiTranslate(" Districts ")}</button>
        </nav>

        {/* Right Action Buttons */}
        <div className="home-nav-actions">
          <LanguageSwitcher />
          <button
            type="button"
            className="home-btn-ghost"
            style={{ fontSize: '13px', padding: '8px 16px' }}
            onClick={() => onNavigateTab('cost')}
          >
            <Sprout size={14} color="#10b981" />
            <span>{__uiTranslate("Cost Tool")}</span>
          </button>

          <button
            type="button"
            className="home-btn-primary"
            onClick={() => onNavigateTab('calculator')}
          >
            <Calculator size={14} />
            <span>{__uiTranslate("Profit Calculator")}</span>
            <ArrowRight size={14} />
          </button>
        </div>
      </div>
    </header>
  );
}
