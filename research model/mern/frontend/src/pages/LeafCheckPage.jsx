import React, { useState } from 'react';
import ProfileBanner from '../components/ProfileBanner';
import ProfileModal from '../components/ProfileModal';
import LeafCheckCard from '../components/LeafCheckCard';

export default function LeafCheckPage({ simulationHook }) {
  const { params, setParams, metadata } = simulationHook;
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Profile Context Banner */}
      <ProfileBanner
        params={params}
        onOpenEditModal={() => setIsEditModalOpen(true)}
      />

      {/* Leaf Check Card with Visual Analysis & Confidence Gauge */}
      <LeafCheckCard crop={params.crop} />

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
