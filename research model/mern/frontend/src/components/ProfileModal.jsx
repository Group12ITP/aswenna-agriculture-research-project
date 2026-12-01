import React, { useState, useEffect } from 'react';
import { useT } from '../i18n/LanguageContext';

export default function ProfileModal({ isOpen, onClose, params, onSave, metadata }) {
  const [formData, setFormData] = useState({ ...params });
  const { t } = useT();

  useEffect(() => {
    setFormData({ ...params });
  }, [params, isOpen]);

  if (!isOpen) return null;

  const crops = metadata?.pooled?.categories?.Crop || ['Paddy', 'Maize', 'Big Onion', 'Potato'];
  const districts = metadata?.pooled?.categories?.District || [
    'Kurunegala',
    'Anuradhapura',
    'Polonnaruwa',
    'Kandy',
    'Matale',
    'Badulla',
    'Hambantota',
    'Jaffna',
  ];

  const handleSubmit = (e) => {
    e.preventDefault();
    onSave({
      ...formData,
      area_acres: parseFloat(formData.area_acres) || 0.5,
      year: parseInt(formData.year, 10) || 2026,
      working_days: parseInt(formData.working_days, 10) || 14,
    });
    onClose();
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-dialog" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>{t('profile_modal.modal_title')}</h2>
          <button className="modal-close-btn" aria-label={t('modal.close_aria')} onClick={onClose}>&times;</button>
        </div>
        <form onSubmit={handleSubmit}>
          <div className="modal-body">
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="inp-crop">{t('profile_modal.crop_label')}</label>
                <select
                  id="inp-crop"
                  className="form-control"
                  value={formData.crop}
                  onChange={(e) => setFormData({ ...formData, crop: e.target.value })}
                >
                  {crops.map((c) => (
                    <option key={c} value={c}>
                      {c === 'Paddy' ? t('crop.paddy_option') : t('crop.' + c, c)}
                    </option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="inp-district">{t('profile_modal.district_label')}</label>
                <select
                  id="inp-district"
                  className="form-control"
                  value={formData.district}
                  onChange={(e) => setFormData({ ...formData, district: e.target.value })}
                >
                  {districts.map((d) => (
                    <option key={d} value={d}>{t('district.' + d, d)}</option>
                  ))}
                </select>
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label htmlFor="inp-season">{t('profile_modal.season_label')}</label>
                <select
                  id="inp-season"
                  className="form-control"
                  value={formData.season}
                  onChange={(e) => setFormData({ ...formData, season: e.target.value })}
                >
                  <option value="Maha">{t('season.Maha')}</option>
                  <option value="Yala">{t('season.Yala')}</option>
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="inp-irrigation">{t('profile_modal.irrigation_label')}</label>
                <select
                  id="inp-irrigation"
                  className="form-control"
                  value={formData.irrigation}
                  onChange={(e) => setFormData({ ...formData, irrigation: e.target.value })}
                >
                  <option value="Irrigated">{t('irrigation.Irrigated')}</option>
                  <option value="Rainfed">{t('irrigation.Rainfed')}</option>
                  <option value="Unspecified">{t('irrigation.Unspecified')}</option>
                </select>
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label htmlFor="inp-area">{t('profile_modal.area_label')}</label>
                <input
                  type="number"
                  id="inp-area"
                  className="form-control"
                  min="0.1"
                  max="500"
                  step="0.1"
                  value={formData.area_acres}
                  onChange={(e) => setFormData({ ...formData, area_acres: e.target.value })}
                  required
                />
              </div>
              <div className="form-group">
                <label htmlFor="inp-year">{t('profile_modal.year_label')}</label>
                <input
                  type="number"
                  id="inp-year"
                  className="form-control"
                  min="2010"
                  max="2035"
                  value={formData.year}
                  onChange={(e) => setFormData({ ...formData, year: e.target.value })}
                  required
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label htmlFor="inp-working-days">{t('profile_modal.working_days_label')}</label>
                <input
                  type="number"
                  id="inp-working-days"
                  className="form-control"
                  min="1"
                  max="100"
                  value={formData.working_days || ''}
                  onChange={(e) => setFormData({ ...formData, working_days: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label htmlFor="inp-modal-model">{t('profile_modal.ml_model_family_label')}</label>
                <select
                  id="inp-modal-model"
                  className="form-control"
                  value={formData.model}
                  onChange={(e) => setFormData({ ...formData, model: e.target.value })}
                >
                  <option value="tree">{t('profile_modal.model_tree_option')}</option>
                  <option value="dl">{t('profile_modal.model_dl_option')}</option>
                  <option value="ensemble">{t('profile_modal.model_ensemble_option')}</option>
                </select>
              </div>
            </div>
          </div>
          <div className="modal-footer">
            <button type="button" className="btn-secondary" onClick={onClose}>{t('profile_modal.cancel')}</button>
            <button type="submit" className="btn-primary">{t('profile_modal.apply_and_recalc')}</button>
          </div>
        </form>
      </div>
    </div>
  );
}
