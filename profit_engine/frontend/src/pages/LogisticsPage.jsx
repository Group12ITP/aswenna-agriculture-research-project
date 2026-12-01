import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../i18n/locale';
import React from 'react';
import { Truck, Store, Fuel } from 'lucide-react';
import advisoryData from '../data/advisory_data.json';

export default function LogisticsPage() {
  __useUiLocale();
  const { vehicles, economic_centres } = advisoryData;

  return (
    <div>
      <div className="page-hero-banner">
        <div className="page-title-wrap">
          <div className="hero-icon-pill" style={{ background: '#fef3c7', color: '#d97706' }}>
            <Truck size={24} />
          </div>
          <div>
            <h2>{__uiTranslate("Dedicated Economic Centres & Logistics Directory")}</h2>
            <p>{__uiTranslate("Wholesale Trading Centres, Transport Fleets, and Practical Fuel Economy Specifications.")}</p>
          </div>
        </div>

        <div className="hero-tag-pill" style={{ background: '#fef3c7', borderColor: '#fde68a', color: '#92400e' }}>
          <Store size={15} />
          <span>{__uiTranslate("14 Economic Centres • 8 Transport Vehicles")}</span>
        </div>
      </div>

      <div className="standalone-view-card">
        <h3>{__uiTranslate("Major Dedicated Economic Centres in Sri Lanka")}</h3>
        <div className="directory-cards-grid">
          {__uiTranslate(economic_centres.map(ec => (
            <div key={ec.name} className="directory-card">
              <div className="directory-card-head">
                <h4>{__uiTranslate(ec.name)}</h4>
                <span className="district-badge">{__uiTranslate(ec.district)}</span>
              </div>
              <p style={{ fontSize: '12px', color: '#64748b' }}>
                <strong>{__uiTranslate("Hub Importance:")}</strong> {__uiTranslate(ec.role)}
              </p>
              <div className="directory-features-list">
                <span className="feature-pill">{__uiTranslate("Wholesale Auctions")}</span>
                <span className="feature-pill">{__uiTranslate("Commission Traders")}</span>
                <span className="feature-pill">{__uiTranslate("Weighbridge")}</span>
              </div>
            </div>
          )))}
        </div>
      </div>

      <div className="standalone-view-card">
        <h3>{__uiTranslate("Farmer Vehicle Fleet & Practical Fuel Economy Matrix")}</h3>
        <p style={{ fontSize: '13px', color: '#64748b', marginBottom: 12 }}>{__uiTranslate(" Benchmarked practical fuel consumptions and typical transport cargo capacities across agrarian corridors. ")}</p>

        <div className="data-table-container">
          <table>
            <thead>
              <tr>
                <th>{__uiTranslate("Vehicle Model")}</th>
                <th>{__uiTranslate("Fuel Type")}</th>
                <th>{__uiTranslate("Practical Economy")}</th>
                <th>{__uiTranslate("Max Payload")}</th>
                <th>{__uiTranslate("Typical Cargo Usage")}</th>
              </tr>
            </thead>
            <tbody>
              {__uiTranslate(vehicles.map(v => (
                <tr key={v.id}>
                  <td><strong>{__uiTranslate(v.name)}</strong></td>
                  <td>
                    <span
                      className="stat-metric-pill"
                      style={{
                        background: v.fuel_type === 'Diesel' ? '#eff6ff' : '#fffbeb',
                        borderColor: v.fuel_type === 'Diesel' ? '#bfdbfe' : '#fde68a',
                        color: v.fuel_type === 'Diesel' ? '#1e40af' : '#92400e'
                      }}
                    >
                      <Fuel size={12} />
                      {__uiTranslate(v.fuel_type)}
                    </span>
                  </td>
                  <td><strong>{__uiTranslate(v.practical_fuel_economy)}</strong></td>
                  <td>{__uiTranslate(v.payload_kg.toLocaleString())}{__uiTranslate(" kg")}</td>
                  <td style={{ color: '#64748b' }}>{__uiTranslate(v.typical_use)}</td>
                </tr>
              )))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
