import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { motion } from 'framer-motion';
import { Sparkles, Lightbulb, CheckCircle } from 'lucide-react';

export default function AiRecommendations({ recommendations = [] }) {
  __useUiLocale();
  if (!recommendations || recommendations.length === 0) return null;

  return (
    <div className="ai-recommendations-section">
      <div className="section-head-row">
        <div className="title-with-sparkle">
          <Sparkles size={18} color="#059669" />
          <h3>{__uiTranslate("Scenario Assumptions & Context")}</h3>
        </div>
        <span className="sub-tag">{__uiTranslate("Planning Context")}</span>
      </div>

      <div className="recommendations-cards-grid">
        {__uiTranslate(recommendations.map((rec, idx) => (
          <motion.div
            key={rec.id || idx}
            whileHover={{ y: -3 }}
            className="ai-rec-card"
          >
            <div className="rec-card-icon-box">
              <Lightbulb size={18} />
            </div>
            <div className="rec-card-content">
              <h4>{__uiTranslate(rec.title)}</h4>
              <p>{__uiTranslate(rec.text || rec.description)}</p>
            </div>
          </motion.div>
        )))}
      </div>
    </div>
  );
}
