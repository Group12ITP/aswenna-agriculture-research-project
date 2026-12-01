import pandas as pd
import numpy as np
import os

def main():
    df = pd.read_csv('coc_model_ready.csv')
    print(f"Original coc_model_ready.csv shape: {df.shape}")

    # Implied wage and ratio
    # Flagged: ratio outside [0.9, 1.1] and Days > 0
    valid_days = (df['Total_Labour_Days'] > 0) & df['Labour_Cost'].notna() & df['Labour_Wage_Rate'].notna()
    implied = df['Labour_Cost'] / df['Total_Labour_Days']
    ratio = df['Labour_Wage_Rate'] / implied

    flagged = valid_days & ((ratio < 0.9) | (ratio > 1.1))
    print(f"Flagged rows count: {flagged.sum()}")

    v2 = df.copy()
    v2['Wage_rate_raw'] = df['Labour_Wage_Rate']
    v2['Wage_rate_fixed'] = False

    v2.loc[flagged, 'Labour_Wage_Rate'] = implied[flagged]
    v2.loc[flagged, 'Wage_rate_fixed'] = True

    os.makedirs('data', exist_ok=True)
    v2.to_csv('data/coc_model_ready_v2.csv', index=False)
    print(f"Saved data/coc_model_ready_v2.csv, shape: {v2.shape}")

    changed_rows = v2[flagged].copy()
    changed_rows['implied_wage'] = implied[flagged]
    changed_rows['original_ratio'] = ratio[flagged]
    changed_rows.to_csv('outputs/wage_fix_log.csv', index=False)
    print(f"Saved outputs/wage_fix_log.csv, rows: {len(changed_rows)}")

    for idx, r in changed_rows.iterrows():
        print(f"Row {idx}: {r['District']} {r['Crop']} {r['Season']} {r['Year_Start']} {r['Irrigation_Type']} | raw={r['Wage_rate_raw']} -> fixed={r['Labour_Wage_Rate']:.2f} (Days={r['Total_Labour_Days']}, Cost={r['Labour_Cost']})")

if __name__ == "__main__":
    main()
