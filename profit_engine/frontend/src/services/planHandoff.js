import { CROP_DISTRICTS_MAP } from '../data/cropDistricts';
import { useCostStore } from '../state/costStore';
import { useCalculatorStore } from '../state/calculatorStore';

export function prepareJourneyCostInputs(journey) {
  const titleCase = value => String(value || '').toLowerCase().replace(/^./, letter => letter.toUpperCase());
  const season = titleCase(journey.selectedSeason);
  const irrigation = titleCase(journey.selectedIrrigation);
  const acreage = Number(journey.acreage);
  if (!['Maha', 'Yala'].includes(season) || !['Irrigated', 'Rainfed', 'Unspecified'].includes(irrigation)) {
    return { error: 'Choose a supported season and irrigation category before opening a calculator.' };
  }
  return { inputs: {
    selectedCrop: journey.selectedCrop,
    selectedDistrict: journey.selectedDistrict,
    selectedSeason: season,
    selectedIrrigation: irrigation,
    acreage,
    // Calendar yield units vary; let the cost service resolve its kg/acre benchmark.
    customYield: '',
  } };
}

export function prepareCalculatorPlan(journey) {
  const districts = CROP_DISTRICTS_MAP[journey.selectedCrop];
  if (!districts?.includes(journey.selectedDistrict)) {
    return { error: 'This crop and district are not covered by the calculator survey records. This does not establish agricultural suitability.' };
  }
  const plan = prepareJourneyCostInputs(journey);
  if (plan.error) return plan;
  if (!Number.isFinite(plan.inputs.acreage) || plan.inputs.acreage < 0.25 || plan.inputs.acreage > 10) {
    return { error: 'The calculators currently support fields from 0.25 to 10 acres.' };
  }
  return plan;
}

export function openCalculatorFromJourney(journey, target, navigate) {
  const plan = prepareCalculatorPlan(journey);
  if (plan.error) return plan;
  if (target === 'cost') {
    useCostStore.setState({ ...plan.inputs, currentStep: 1, isResultView: false,
      costResult: null, error: null, isLoading: false });
  } else if (target === 'calculator') {
    useCalculatorStore.setState({ ...plan.inputs, currentStep: 1, isResultView: false,
      isCalculatingScreen: false, liveData: null, errorMessage: null,
      customMarketPrice: '', isCalculating: false });
  } else {
    return { error: 'Unknown calculator destination.' };
  }
  navigate(target);
  return plan;
}
