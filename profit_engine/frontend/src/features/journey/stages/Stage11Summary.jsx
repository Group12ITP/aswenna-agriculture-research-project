import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useMemo } from 'react';
import { motion } from 'framer-motion';
import { Calendar, Download, Sparkles, CheckCircle2, Award, MapPin, Sprout, Droplets, Shield, Trophy, DollarSign, RotateCcw } from 'lucide-react';
import { useJourneyStore } from '../state/journeyStore.js';

export default function Stage11Summary({ onBack, onReset }) {
  __useUiLocale();
  const selectedCrop = useJourneyStore(s => s.selectedCrop);
  const selectedDistrict = useJourneyStore(s => s.selectedDistrict);
  const selectedZone = useJourneyStore(s => s.selectedZone);
  const selectedIrrigation = useJourneyStore(s => s.selectedIrrigation);
  const selectedSeason = useJourneyStore(s => s.selectedSeason);
  const plantingDate = useJourneyStore(s => s.plantingDate);
  const acreage = useJourneyStore(s => s.acreage);
  const journeyPlan = useJourneyStore(s => s.journeyPlan);
  const setStage = useJourneyStore(s => s.setStage);

  // Fertilizer schedule
  const fertSchedule = journeyPlan?.fertilizer?.schedule || [];
  const harvestPlan = journeyPlan?.harvest || {
    expectedStartDate: null,
    expectedEndDate: null
  };

  // Compile full chronologically sorted roadmap events
  const roadmapEvents = useMemo(() => {
    const events = [];

    // 1. Planting Day
    events.push({
      id: 'event_plant',
      date: plantingDate,
      category: 'Planting',
      title: `Planting / Seeding of ${selectedCrop}`,
      desc: `Direct seed or seedling transplanting for ${acreage} ac in ${selectedDistrict} (${selectedZone} zone).`,
      icon: Sprout,
      color: '#059669',
      bg: '#ecfdf5'
    });

    // 2. Fertilizer applications
    fertSchedule.forEach(f => {
      events.push({
        id: f.id,
        date: f.applicationDate,
        category: 'Fertilizer',
        title: f.label,
        desc: `Apply Urea: ${f.scaledTotal.urea} kg, TSP: ${f.scaledTotal.tsp} kg, MOP: ${f.scaledTotal.mop} kg.`,
        icon: Droplets,
        color: '#2563eb',
        bg: '#eff6ff'
      });
    });

    // Export only operations with dates supplied by the resolved calendar plan.
    (journeyPlan?.operations || []).forEach((operation, index) => {
      if (!operation.targetStartDate) return;
      events.push({ id: `operation_${index}`, date: operation.targetStartDate,
        category: 'Calendar operation', title: operation.label || operation.key,
        desc: operation.details || 'Estimated operation timing from the selected calendar plan.',
        icon: Sprout, color: '#059669', bg: '#ecfdf5' });
    });
    if (harvestPlan.expectedStartDate) events.push({
      id: 'event_harvest', date: harvestPlan.expectedStartDate, category: 'Harvest',
      title: `Estimated harvest window: ${selectedCrop}`,
      desc: 'Planning estimate from the selected calendar. Confirm crop maturity in the field.',
      icon: Trophy, color: '#059669', bg: '#ecfdf5'
    });

    return events.filter(event => typeof event.date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(event.date) && Number.isFinite(Date.parse(event.date))).sort((a, b) => new Date(a.date) - new Date(b.date));
  }, [plantingDate, selectedCrop, acreage, selectedDistrict, selectedZone, fertSchedule, harvestPlan, journeyPlan]);

  // Generate and Download .ics iCalendar file
  const handleDownloadICS = () => {
    let icsContent = [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//Aswenna Agrotechnology DSS//Sri Lanka DOA Farm Journey//EN',
      'CALSCALE:GREGORIAN',
      'METHOD:PUBLISH',
      `X-WR-CALNAME:Aswenna_${selectedCrop.replace(/\s+/g, '_')}_Schedule`,
      'X-WR-TIMEZONE:Asia/Colombo'
    ];

    roadmapEvents.forEach((ev, idx) => {
      const cleanDate = ev.date.replace(/-/g, '');
      const uid = `aswenna_${selectedCrop.toLowerCase().replace(/\s+/g, '_')}_${idx}_${cleanDate}@aswenna.lk`;
      const now = new Date().toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z';

      icsContent.push('BEGIN:VEVENT');
      icsContent.push(`UID:${uid}`);
      icsContent.push(`DTSTAMP:${now}`);
      icsContent.push(`DTSTART;VALUE=DATE:${cleanDate}`);
      const nextDate = new Date(ev.date + 'T00:00:00Z');
      nextDate.setUTCDate(nextDate.getUTCDate() + 1);
      icsContent.push(`DTEND;VALUE=DATE:${nextDate.toISOString().slice(0, 10).replace(/-/g, '')}`);
      icsContent.push(`SUMMARY:Aswenna: ${ev.title}`);
      icsContent.push(`DESCRIPTION:${ev.desc}`);
      icsContent.push(`LOCATION:${selectedDistrict}, Sri Lanka`);
      icsContent.push('STATUS:CONFIRMED');
      icsContent.push('END:VEVENT');
    });

    icsContent.push('END:VCALENDAR');

    const blob = new Blob([icsContent.join('\r\n')], { type: 'text/calendar;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `Aswenna_${selectedCrop.replace(/\s+/g, '_')}_Season_Roadmap.ics`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="stage-page-layout">
      {/* 1. Stage Header */}
      <div className="stage-header-block">
        <div className="stage-badge-pill">{__uiTranslate("Stage 11 of 11 • Complete Season Cultivation Roadmap")}</div>
        <h1 className="stage-main-title">{__uiTranslate(selectedCrop)}{__uiTranslate(" Cultivation Roadmap")}</h1>
        <p className="stage-subtitle">{__uiTranslate(" Your calendar-based planning roadmap from planting to market in ")}{__uiTranslate(selectedDistrict)}{__uiTranslate(" (")}{__uiTranslate(selectedZone)}{__uiTranslate(" zone). Download directly to your phone calendar. ")}</p>
      </div>

      {/* 2. One-Click Calendar Download Card */}
      <div className="ics-download-card">
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
            <Calendar size={22} style={{ color: '#059669' }} />
            <h3 style={{ fontFamily: 'var(--font-heading)', fontSize: '18px', fontWeight: 800, color: '#064e3b', margin: 0 }}>{__uiTranslate(" Export Schedule to Your Phone (.ics) ")}</h3>
          </div>
          <p style={{ fontSize: '13px', color: '#065f46', margin: 0, lineHeight: 1.45, maxWidth: '680px' }}>{__uiTranslate(" Import the dated planning events into your calendar application. Reminder notifications depend on your calendar settings. ")}</p>
        </div>

        <button
          type="button"
          onClick={handleDownloadICS}
          className="ics-download-btn"
        >
          <Download size={18} />
          <span>{__uiTranslate("Download Calendar (.ics)")}</span>
        </button>
      </div>

      {/* 3. Summary Profile Grid */}
      <div className="profit-kpi-grid">
        <div className="kpi-tile">
          <span className="kpi-label">{__uiTranslate("Field Location")}</span>
          <span className="kpi-value" style={{ fontSize: '18px', color: '#0f172a' }}>
            {__uiTranslate(selectedDistrict)}{__uiTranslate(" (")}{__uiTranslate(selectedZone?.toUpperCase())}{__uiTranslate(") ")}</span>
          <span style={{ fontSize: '11px', color: '#64748b' }}>
            {__uiTranslate(selectedIrrigation?.toUpperCase())}{__uiTranslate(" • ")}{__uiTranslate(selectedSeason?.toUpperCase())}{__uiTranslate(" SEASON ")}</span>
        </div>

        <div className="kpi-tile">
          <span className="kpi-label">{__uiTranslate("Acreage & Planting")}</span>
          <span className="kpi-value" style={{ fontSize: '18px', color: '#059669' }}>
            {__uiTranslate(acreage)} {__uiTranslate(acreage === 1 ? 'Acre' : 'Acres')}{__uiTranslate(" • ")}{__uiTranslate(plantingDate)}
          </span>
          <span style={{ fontSize: '11px', color: '#64748b' }}>{__uiTranslate(" Harvest: ")}{__uiTranslate(harvestPlan.expectedStartDate || 'Unavailable')}
          </span>
        </div>

        <div className="kpi-tile">
          <span className="kpi-label">{__uiTranslate("Total Nutrients")}</span>
          <span className="kpi-value" style={{ fontSize: '18px', color: '#2563eb' }}>
            {__uiTranslate(journeyPlan?.fertilizer?.shoppingList?.urea_kg || 78)}{__uiTranslate(" kg Urea ")}</span>
          <span style={{ fontSize: '11px', color: '#64748b' }}>
            {__uiTranslate(journeyPlan?.fertilizer?.shoppingList?.tsp_kg || 40)}{__uiTranslate(" kg TSP • ")}{__uiTranslate(journeyPlan?.fertilizer?.shoppingList?.mop_kg || 34)}{__uiTranslate(" kg MOP ")}</span>
        </div>
      </div>

      {/* 4. Complete Dated Roadmap Timeline Stack */}
      <section className="form-section-card">
        <div className="section-card-header">
          <Calendar size={18} className="section-icon" />
          <div>
            <h3 className="section-title">{__uiTranslate("Dated Agronomic Timeline (Sri Lanka DOA Guidelines)")}</h3>
            <p className="section-subtext">{__uiTranslate("Chronological operations mapped to your field dates")}</p>
          </div>
        </div>

        <div className="roadmap-timeline-stack" style={{ marginTop: '14px' }}>
          {__uiTranslate(roadmapEvents.map((ev, index) => {
            const Icon = ev.icon;
            return (
              <div key={ev.id} className="roadmap-event-row">
                <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
                  <div style={{
                    width: '38px',
                    height: '38px',
                    borderRadius: '10px',
                    background: ev.bg,
                    color: ev.color,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0
                  }}>
                    <Icon size={18} />
                  </div>

                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '2px' }}>
                      <span style={{ fontSize: '14px', fontWeight: 700, color: '#0f172a' }}>{__uiTranslate(ev.title)}</span>
                      <span style={{ fontSize: '10.5px', fontWeight: 700, color: ev.color, background: ev.bg, padding: '2px 7px', borderRadius: '4px' }}>
                        {__uiTranslate(ev.category)}
                      </span>
                    </div>
                    <p style={{ fontSize: '12px', color: '#64748b', margin: 0, lineHeight: 1.4 }}>
                      {__uiTranslate(ev.desc)}
                    </p>
                  </div>
                </div>

                <span className="event-date-chip">
                  {__uiTranslate(ev.date)}
                </span>
              </div>
            );
          }))}
        </div>
      </section>

      {/* 5. Stage Navigation Footer */}
      <div className="stage-bottom-action-panel">
        <button
          type="button"
          onClick={onBack}
          className="stage-back-btn"
          aria-label={__uiTranslate("Return to Stage 10: Sell & Profit")}
        >
          <span>{__uiTranslate("Back: Sell & Profit")}</span>
        </button>

        <button
          type="button"
          onClick={() => setStage(1)}
          className="stage-back-btn"
          style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}
        >
          <RotateCcw size={16} />
          <span>{__uiTranslate("Plan Another Crop")}</span>
        </button>

        <button
          type="button"
          onClick={handleDownloadICS}
          className="stage-next-btn"
        >
          <Download size={18} />
          <span>{__uiTranslate("Download .ics Calendar")}</span>
        </button>
      </div>
    </div>
  );
}
