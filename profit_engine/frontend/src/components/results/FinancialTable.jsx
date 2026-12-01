import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';

export default function FinancialTable({ rows = [], totalCost = 0 }) {
  __useUiLocale();
  return (
    <div className="financial-statement-card">
      <div className="card-head">
        <h4>{__uiTranslate("Detailed Production & Freight Accounting Statement")}</h4>
        <span className="tag">{__uiTranslate("Audit Statement")}</span>
      </div>

      <div className="table-responsive-box">
        <table className="financial-table">
          <thead>
            <tr>
              <th>{__uiTranslate("Operational Expenditure Head")}</th>
              <th>{__uiTranslate("Normative Field Basis & Rate")}</th>
              <th style={{ textAlign: 'right' }}>{__uiTranslate("Expenditure (LKR)")}</th>
            </tr>
          </thead>
          <tbody>
            {__uiTranslate(rows.map((row, idx) => (
              <tr key={idx}>
                <td>
                  <strong>{__uiTranslate(row.item)}</strong>
                </td>
                <td style={{ color: '#64748b' }}>
                  {__uiTranslate(row.rate || row.unit || 'Standard normative rate')}
                </td>
                <td style={{ textAlign: 'right', fontWeight: 600 }}>{__uiTranslate(" LKR ")}{__uiTranslate(Math.round(row.cost || row.amount || 0).toLocaleString())}
                </td>
              </tr>
            )))}
            <tr className="total-row">
              <td>{__uiTranslate("Total Comprehensive Cultivation Outlay")}</td>
              <td style={{ color: '#64748b' }}>{__uiTranslate("Includes on-farm production and logistics")}</td>
              <td style={{ textAlign: 'right', color: '#047857', fontWeight: 700, fontSize: 15 }}>{__uiTranslate(" LKR ")}{__uiTranslate(Math.round(totalCost).toLocaleString())}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}
