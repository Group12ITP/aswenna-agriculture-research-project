import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useRef, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Check, Lock, ChevronRight } from 'lucide-react';
import { useJourneyStore, JOURNEY_STAGES } from '../state/journeyStore.js';

export default function JourneyPath() {
  __useUiLocale();
  const currentStage = useJourneyStore(s => s.currentStage);
  const setStage = useJourneyStore(s => s.setStage);
  const completedStages = useJourneyStore(s => s.completedStages);
  const pathScrollRef = useRef(null);

  // Auto-scroll the milestone into view smoothly
  useEffect(() => {
    if (pathScrollRef.current) {
      const activeEl = pathScrollRef.current.querySelector(`.milestone-btn[data-stage="${currentStage}"]`);
      if (activeEl) {
        activeEl.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
      }
    }
  }, [currentStage]);

  return (
    <div className="journey-path-shell" role="navigation" aria-label={__uiTranslate("Farm Journey Stages")}>
      <div className="journey-path-track-container" ref={pathScrollRef}>
        <div className="journey-path-track">
          {__uiTranslate(JOURNEY_STAGES.map((st, idx) => {
            const isCompleted = completedStages.includes(st.id) || st.id < currentStage;
            const isActive = st.id === currentStage;
            const isLocked = st.id > currentStage;

            return (
              <React.Fragment key={st.id}>
                {/* Milestone Node */}
                <button
                  type="button"
                  data-stage={st.id}
                  disabled={isLocked}
                  onClick={() => !isLocked && setStage(st.id)}
                  className={`milestone-btn ${isActive ? 'active' : ''} ${isCompleted ? 'completed' : ''} ${isLocked ? 'locked' : ''}`}
                  title={__uiTranslate(`${st.id}. ${st.title} ${isCompleted ? '(Completed)' : isActive ? '(Current)' : '(Locked)'}`)}
                  aria-current={isActive ? 'step' : undefined}
                >
                  <div className="milestone-disc">
                    {/* Animated Walking Farmer Marker for Active Stage */}
                    {__uiTranslate(isActive && (
                      <motion.div
                        className="farmer-marker-avatar"
                        layoutId="activeFarmerMarker"
                        transition={{ type: 'spring', stiffness: 350, damping: 25 }}
                      >
                        <span className="farmer-emoji" role="img" aria-label={__uiTranslate("Farmer Walking")}>{__uiTranslate(" 👨‍🌾 ")}</span>
                        <div className="marker-beacon-pulse" />
                      </motion.div>
                    ))}

                    {__uiTranslate(isCompleted && !isActive ? (
                      <Check size={14} className="milestone-icon-check" />
                    ) : isLocked ? (
                      <Lock size={12} className="milestone-icon-lock" />
                    ) : (
                      <span className="milestone-number">{__uiTranslate(st.id)}</span>
                    ))}
                  </div>

                  <div className="milestone-label-box">
                    <span className="milestone-step-text">{__uiTranslate("Stage ")}{__uiTranslate(st.id)}</span>
                    <span className="milestone-name-text">{__uiTranslate(st.shortTitle)}</span>
                  </div>
                </button>

                {/* Connecting Path Segment */}
                {__uiTranslate(idx < JOURNEY_STAGES.length - 1 && (
                  <div className={`path-segment-connector ${st.id < currentStage ? 'filled' : ''}`}>
                    <div className="connector-line-glow" />
                  </div>
                ))}
              </React.Fragment>
            );
          }))}
        </div>
      </div>
    </div>
  );
}
