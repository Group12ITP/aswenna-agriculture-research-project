import React from 'react';
import { useT } from '../i18n/LanguageContext';

export default function ProfileBanner({ params, onOpenEditModal }) {
  const { t } = useT();

  return (
    <div className="profile-banner">
      <div className="profile-items">
        <div className="profile-metric">
          <div className="profile-icon">
            <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
            </svg>
          </div>
          <div className="profile-meta">
            <span className="profile-label">{t('profile.district_title')}</span>
            <span className="profile-val">{t('district.' + params.district, params.district)}</span>
          </div>
        </div>

        <div className="profile-metric">
          <div className="profile-icon">
            <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 6h16M4 10h16M4 14h16M4 18h16" />
            </svg>
          </div>
          <div className="profile-meta">
            <span className="profile-label">{t('profile.field_size_title')}</span>
            <span className="profile-val">{params.area_acres} {t('profile.acre_unit')}</span>
          </div>
        </div>

        <div className="profile-metric">
          <div className="profile-icon">
            <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
            </svg>
          </div>
          <div className="profile-meta">
            <span className="profile-label">{t('profile.season_year_title')}</span>
            <span className="profile-val">{t('season.' + params.season, params.season)} {params.year}</span>
          </div>
        </div>

        <div className="profile-metric">
          <div className="profile-icon">
            <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <div className="profile-meta">
            <span className="profile-label">{t('profile.crop_title')}</span>
            <span className="profile-val">{t('crop.' + params.crop, params.crop)}</span>
          </div>
        </div>
      </div>

      <button className="btn-edit-profile" onClick={onOpenEditModal}>
        <svg width="15" height="15" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z" />
        </svg>
        {t('profile.edit_profile_btn')}
      </button>
    </div>
  );
}
