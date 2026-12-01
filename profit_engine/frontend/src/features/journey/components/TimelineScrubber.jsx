import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useState, useEffect, useRef } from 'react';
import { Play, Pause, RotateCcw, Calendar, Sun, CloudRain } from 'lucide-react';
import { useJourneyStore } from '../state/journeyStore.js';
import { addDays } from '../../../services/journeyPlanner.js';

export default function TimelineScrubber({ maxDays = 120 }) {
  __useUiLocale();
  const daysSincePlanting = useJourneyStore(s => s.daysSincePlanting);
  const setDaysSincePlanting = useJourneyStore(s => s.setDaysSincePlanting);
  const plantingDate = useJourneyStore(s => s.plantingDate);
  const journeyPlan = useJourneyStore(s => s.journeyPlan);

  const [isPlaying, setIsPlaying] = useState(false);
  const animationTimerRef = useRef(null);

  // Playback timer
  useEffect(() => {
    if (isPlaying) {
      animationTimerRef.current = setInterval(() => {
        setDaysSincePlanting(prev => {
          if (prev >= maxDays) {
            setIsPlaying(false);
            return prev;
          }
          return prev + 1;
        });
      }, 150);
    } else {
      if (animationTimerRef.current) clearInterval(animationTimerRef.current);
    }
    return () => {
      if (animationTimerRef.current) clearInterval(animationTimerRef.current);
    };
  }, [isPlaying, maxDays, setDaysSincePlanting]);

  // Growth Stage Label
  let stageLabel = 'Germination';
  let stageColor = '#10b981';
  if (daysSincePlanting <= 7) {
    stageLabel = 'Seeding / Germination';
    stageColor = '#10b981';
  } else if (daysSincePlanting <= 35) {
    stageLabel = 'Early Vegetative';
    stageColor = '#34d399';
  } else if (daysSincePlanting <= 65) {
    stageLabel = 'Active Bulbing / Flowering';
    stageColor = '#fbbf24';
  } else if (daysSincePlanting <= 90) {
    stageLabel = 'Maturity & Ripening';
    stageColor = '#f59e0b';
  } else {
    stageLabel = 'Harvest Ready';
    stageColor = '#ec4899';
  }

  const currentDateEstimate = addDays(plantingDate || new Date(), daysSincePlanting);

  const milestones = [
    { day: 0, label: 'Plant' },
    { day: 14, label: '1st Feed' },
    { day: 35, label: '2nd Feed' },
    { day: 65, label: 'Bulb/Flower' },
    { day: 90, label: 'Harvest' }
  ];

  return (
    <div className="timeline-scrubber-card" role="region" aria-label={__uiTranslate("Crop growth timeline scrubber")}>
      <div className="scrubber-top-bar">
        <div className="scrubber-info-cluster">
          <div className="scrubber-days-badge">
            <span className="days-number">{__uiTranslate("Day ")}{__uiTranslate(daysSincePlanting)}</span>
            <span className="days-sublabel">{__uiTranslate("of ")}{__uiTranslate(maxDays)}{__uiTranslate("d cycle")}</span>
          </div>

          <div className="scrubber-date-badge" title={__uiTranslate("Estimated Calendar Date")}>
            <Calendar size={14} />
            <span>{__uiTranslate(currentDateEstimate)}</span>
          </div>

          <div
            className="growth-stage-pill"
            style={{ borderColor: stageColor, color: stageColor }}
          >
            <span className="growth-pulse-dot" style={{ backgroundColor: stageColor }} />
            <span>{__uiTranslate(stageLabel)}</span>
          </div>
        </div>

        {/* Playback Controls */}
        <div className="scrubber-controls">
          <button
            type="button"
            className="scrubber-play-btn"
            onClick={() => setIsPlaying(!isPlaying)}
            aria-label={__uiTranslate(isPlaying ? 'Pause animation' : 'Play timeline animation')}
          >
            {__uiTranslate(isPlaying ? <Pause size={16} /> : <Play size={16} />)}
            <span>{__uiTranslate(isPlaying ? 'Pause' : 'Simulate Growth')}</span>
          </button>

          <button
            type="button"
            className="scrubber-reset-btn"
            onClick={() => {
              setIsPlaying(false);
              setDaysSincePlanting(0);
            }}
            title={__uiTranslate("Reset to Day 0")}
            aria-label={__uiTranslate("Reset to Day 0")}
          >
            <RotateCcw size={14} />
          </button>
        </div>
      </div>

      {/* Slider Bar */}
      <div className="scrubber-slider-wrap">
        <input
          type="range"
          min="0"
          max={maxDays}
          value={daysSincePlanting}
          onChange={(e) => {
            setIsPlaying(false);
            setDaysSincePlanting(Number(e.target.value));
          }}
          className="scrubber-range-slider"
          aria-label={__uiTranslate("Days since planting timeline slider")}
        />

        {/* Key Milestone Markers along the track */}
        <div className="scrubber-milestones-row">
          {__uiTranslate(milestones.map(m => (
            <button
              key={m.day}
              type="button"
              className={`milestone-marker-tick ${daysSincePlanting >= m.day ? 'reached' : ''}`}
              style={{ left: `${(m.day / maxDays) * 100}%` }}
              onClick={() => {
                setIsPlaying(false);
                setDaysSincePlanting(m.day);
              }}
              title={__uiTranslate(`Jump to Day ${m.day} (${m.label})`)}
            >
              <div className="tick-dot" />
              <span className="tick-label">{__uiTranslate(m.label)}</span>
            </button>
          )))}
        </div>
      </div>
    </div>
  );
}
