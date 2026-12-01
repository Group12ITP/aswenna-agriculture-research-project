import { Check } from 'lucide-react';
import { useEffect, useRef } from 'react';
import { translate as t } from '../../i18n/locale';

export default function PlanningSteps({ steps, current, onStep, canVisit }) {
  const nav = useRef(null);
  const previous = useRef(current);
  useEffect(() => {
    if (previous.current === current) return;
    previous.current = current;
    nav.current?.querySelector('[aria-current="step"]')?.focus({ preventScroll: true });
    nav.current?.scrollIntoView?.({ block: 'start' });
  }, [current]);
  return <nav ref={nav} aria-label={t('Planner steps')} className="planning-steps">
    {steps.map((label, index) => <button key={label} type="button"
      aria-current={index === current ? 'step' : undefined}
      disabled={!canVisit(index)} onClick={() => onStep(index)}>
      <span className="planning-step-number">{index < current ? <Check size={16} /> : index + 1}</span>
      <span>{t(label)}</span>
    </button>)}
  </nav>;
}
