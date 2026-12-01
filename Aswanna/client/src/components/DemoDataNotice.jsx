import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { apiFetch } from '../utils/api.js';

export default function DemoDataNotice() {
  const { t } = useTranslation();
  const { data } = useQuery({ queryKey: ['demo-profile-marker'], queryFn: () => apiFetch('/farmer-profile?pageSize=100') });
  const profiles = data?.items || [];
  if (!profiles.some(profile => profile.clientRequestId === 'aswanna-demo-profile-v1')) return null;
  return <div role="note" className="mb-4 rounded-card border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-950">
    <strong>{t('demo.title')}</strong><p className="mt-1">{t('demo.description')}</p>
  </div>;
}
