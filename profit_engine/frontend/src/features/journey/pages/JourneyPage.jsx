import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useJourneyStore, JOURNEY_STAGES } from '../state/journeyStore.js';
import JourneyPath from '../components/JourneyPath.jsx';
import TimelineScrubber from '../components/TimelineScrubber.jsx';

import Stage01Choose from '../stages/Stage01Choose.jsx';
import Stage02Locate from '../stages/Stage02Locate.jsx';
import Stage03PlanSeason from '../stages/Stage03PlanSeason.jsx';
import Stage04PrepareLand from '../stages/Stage04PrepareLand.jsx';
import Stage05Plant from '../stages/Stage05Plant.jsx';
import Stage06Feed from '../stages/Stage06Feed.jsx';
import Stage07WaterWeather from '../stages/Stage07WaterWeather.jsx';
import Stage08Protect from '../stages/Stage08Protect.jsx';
import Stage09Harvest from '../stages/Stage09Harvest.jsx';
import Stage10SellProfit from '../stages/Stage10SellProfit.jsx';
import Stage11Summary from '../stages/Stage11Summary.jsx';
import '../styles/journey.css';

// Stage Transition Animation Variants
const pageVariants = {
  initial: { opacity: 0, x: 20 },
  animate: { opacity: 1, x: 0, transition: { duration: 0.35, ease: 'easeOut' } },
  exit: { opacity: 0, x: -20, transition: { duration: 0.25, ease: 'easeIn' } }
};

export default function JourneyPage({ onNavigateTab }) {
  __useUiLocale();
  const currentStage = useJourneyStore(s => s.currentStage);
  const calendarData = useJourneyStore(s => s.calendarData);
  const nextStage = useJourneyStore(s => s.nextStage);
  const prevStage = useJourneyStore(s => s.prevStage);
  const recalculateZoneAndPlan = useJourneyStore(s => s.recalculateZoneAndPlan);

  // Initialize resolution and plan on mount
  useEffect(() => {
    recalculateZoneAndPlan();
    if (typeof window !== 'undefined') {
      window.__journeyStore = useJourneyStore;
    }
  }, [recalculateZoneAndPlan]);

  return (
    <div className="journey-page-root">
      {/* 1. Top Persistent Winding Journey Milestone Path */}
      <header className="journey-top-header">
        <div className="journey-header-inner">
          <div className="journey-brand-meta">
            <span className="journey-badge-tag">{__uiTranslate("ASWENNA ADVENTURE DSS")}</span>
            <h2 className="journey-heading-title">{__uiTranslate("Farm Journey: Cultivation Roadmap")}</h2>
          </div>
          <JourneyPath />
        </div>
        <p role="note" style={{ padding: '8px 24px', fontSize: 12 }}>{__uiTranslate(" Historical calendar reference: ")}{__uiTranslate(calendarData?.source_year || 'source year unavailable')}{__uiTranslate(". Calendar entries support planning; field suitability, weather, treatment needs, and savings are not validated by this interface. ")}</p>
      </header>

      {/* 2. Main Active Stage Container with Framer-Motion Transitions */}
      <main className="journey-stage-viewport">
        <AnimatePresence mode="wait">
          <motion.div
            key={currentStage}
            variants={pageVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            className="journey-stage-content-wrap"
          >
            {__uiTranslate(currentStage === 1 && (
              <Stage01Choose onNext={nextStage} />
            ))}

            {__uiTranslate(currentStage === 2 && (
              <Stage02Locate onNext={nextStage} onBack={prevStage} />
            ))}

            {__uiTranslate(currentStage === 3 && (
              <Stage03PlanSeason onNext={nextStage} onBack={prevStage} />
            ))}

            {__uiTranslate(currentStage === 4 && (
              <Stage04PrepareLand onNext={nextStage} onBack={prevStage} />
            ))}

            {__uiTranslate(currentStage === 5 && (
              <Stage05Plant onNext={nextStage} onBack={prevStage} />
            ))}

            {__uiTranslate(currentStage === 6 && (
              <Stage06Feed onNext={nextStage} onBack={prevStage} />
            ))}

            {__uiTranslate(currentStage === 7 && (
              <Stage07WaterWeather onNext={nextStage} onBack={prevStage} />
            ))}

            {__uiTranslate(currentStage === 8 && (
              <Stage08Protect onNext={nextStage} onBack={prevStage} />
            ))}

            {__uiTranslate(currentStage === 9 && (
              <Stage09Harvest onNext={nextStage} onBack={prevStage} />
            ))}

            {__uiTranslate(currentStage === 10 && (
              <Stage10SellProfit onNext={nextStage} onBack={prevStage} onNavigateTab={onNavigateTab} />
            ))}

            {__uiTranslate(currentStage === 11 && (
              <Stage11Summary onBack={prevStage} />
            ))}
          </motion.div>
        </AnimatePresence>
      </main>

      {/* 3. Bottom Persistent Timeline Scrubber */}
      <footer className="journey-bottom-footer">
        <TimelineScrubber maxDays={120} />
      </footer>
    </div>
  );
}
