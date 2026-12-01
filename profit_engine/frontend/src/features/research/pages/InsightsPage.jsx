import React, { useState } from 'react';
import ProfileBanner from '../components/ProfileBanner';
import ProfileModal from '../components/ProfileModal';
import WageHistoryChart from '../components/charts/WageHistoryChart';
import CropCoverageChart from '../components/charts/CropCoverageChart';
import { useT } from '../i18n/LanguageContext';

export default function InsightsPage({ simulationHook }) {
  const { t } = useT();
  const { params, setParams, simulationData, metadata } = simulationHook;
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);

  const wageHistory = simulationData?.wage_history || [];
  const wagePrediction = simulationData?.wage_prediction || null;
  const crop = params.crop || 'Paddy';

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Profile Context Banner */}
      <ProfileBanner
        params={params}
        onOpenEditModal={() => setIsEditModalOpen(true)}
      />

      {/* Grid of Two Insight Charts */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 420px), 1fr))', gap: '1.5rem' }}>
        {/* Wage History Line Chart */}
        <WageHistoryChart
          wageHistory={wageHistory}
          wagePrediction={wagePrediction}
          crop={crop}
        />

        {/* Survey Data Coverage Chart */}
        <CropCoverageChart
          crop={crop}
          metadata={metadata}
        />
      </div>

      {/* Information Cards: How it Works & Data and Method */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 420px), 1fr))', gap: '1.5rem' }}>
        {/* How it Works Section */}
        <div className="chart-card-box">
          <div className="chart-header-row">
            <div>
              <h3 className="chart-heading">{t('insights.how_it_works_heading')}</h3>
              <p className="chart-subheading">{t('insights.how_it_works_subheading')}</p>
            </div>
          </div>

          <div className="insights-info-list">
            <div className="insights-info-item">
              <strong>{t('insights.sec1_title')}</strong>
              <p>{t('insights.sec1_p')}</p>
            </div>


            <div className="insights-info-item">
              <strong>{t('insights.sec3_title')}</strong>
              <p>{t('insights.sec3_p')}</p>
            </div>

            <div className="insights-info-item">
              <strong>{t('insights.sec4_title')}</strong>
              <p>{t('insights.sec4_p')}</p>
            </div>
          </div>
        </div>

        {/* Data & Method Section */}
        <div className="chart-card-box">
          <div className="chart-header-row">
            <div>
              <h3 className="chart-heading">{t('insights.data_method_heading')}</h3>
              <p className="chart-subheading">{t('insights.data_method_subheading')}</p>
            </div>
          </div>

          <ul className="insights-method-list">
            <li>
              <strong>{t('insights.data_source_label')}</strong> {t('insights.data_source_val')}
            </li>
            <li>
              <strong>{t('insights.models_label')}</strong> {t('insights.models_val')}
            </li>
            <li>
              <strong>{t('insights.ranges_label')}</strong> {t('insights.ranges_val')}
            </li>
            <li>
              <strong>{t('insights.limits_label')}</strong> {t('insights.limits_val')}
            </li>
          </ul>
        </div>
      </div>

      {/* Edit Profile Modal */}
      <ProfileModal
        isOpen={isEditModalOpen}
        onClose={() => setIsEditModalOpen(false)}
        params={params}
        onSave={(newParams) => setParams(newParams)}
        metadata={metadata}
      />
    </div>
  );
}
