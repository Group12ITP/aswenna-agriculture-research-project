import { createContext, useContext } from 'react';
export const ResearchNavigation = createContext(() => {});
export const RESEARCH_ROUTES = {
  '/simulation': 'research-inputs',
  '/budget': 'research-budget',
  '/leaf-check': 'research-leaf',
  '/compare': 'research-compare',
  '/insights': 'research-insights',
};
export function useNavigate() {
  const onNavigate = useContext(ResearchNavigation);
  return path => {
    const tab = RESEARCH_ROUTES[path];
    if (tab) onNavigate(tab);
  };
}
