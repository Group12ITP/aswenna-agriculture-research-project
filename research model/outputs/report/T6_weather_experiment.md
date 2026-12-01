# Table T6: Weather and Policy Features Experiment (Forward Chaining 2018..2025)

| target | variant | variant_desc | features | n_test | row_weighted_mae | skill_vs_a | mae_diff_vs_a | ci_95_low | ci_95_high | excludes_zero | Deployment_Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Seed_kg_ac | a | deployed | deployed_base | 107 | 3.6674 | 0.0 | 0.0 | 0.0 | 0.0 | False | Deployed Base |
| Seed_kg_ac | b | + policy_ban | policy_ban | 107 | 3.7073 | -0.0109 | 0.0399 | 0.0102 | 0.0793 | True | Tested, not deployed |
| Seed_kg_ac | c | + rain_pre, temp_pre | rain_pre+temp_pre | 107 | 3.6633 | 0.0011 | -0.0041 | -0.1663 | 0.153 | False | Tested, not deployed |
| Seed_kg_ac | d | + rain_clim, temp_clim | rain_clim+temp_clim | 107 | 3.5485 | 0.0324 | -0.1189 | -0.3232 | 0.0478 | False | Tested, not deployed |
| Seed_kg_ac | e | + policy_ban, rain_pre, temp_pre | policy_ban+rain_pre+temp_pre | 107 | 3.6634 | 0.0011 | -0.004 | -0.1634 | 0.1544 | False | Tested, not deployed |
| Seed_kg_ac | f | ORACLE_ONLY: (a) + inseason | ORACLE_ONLY_rain_inseason+ORACLE_ONLY_temp_inseason | 107 | 3.9062 | -0.0651 | 0.2388 | 0.072 | 0.3676 | True | Tested, not deployed (ORACLE research ceiling) |
| Urea_kg_ac | a | deployed | deployed_base | 171 | 16.079 | 0.0 | 0.0 | 0.0 | 0.0 | False | Deployed Base |
| Urea_kg_ac | b | + policy_ban | policy_ban | 171 | 15.8549 | 0.0139 | -0.2241 | -0.6502 | 0.1723 | False | Tested, not deployed |
| Urea_kg_ac | c | + rain_pre, temp_pre | rain_pre+temp_pre | 171 | 16.2317 | -0.0095 | 0.1527 | -0.2788 | 0.661 | False | Tested, not deployed |
| Urea_kg_ac | d | + rain_clim, temp_clim | rain_clim+temp_clim | 171 | 16.1325 | -0.0033 | 0.0536 | -0.2937 | 0.3617 | False | Tested, not deployed |
| Urea_kg_ac | e | + policy_ban, rain_pre, temp_pre | policy_ban+rain_pre+temp_pre | 171 | 15.8469 | 0.0144 | -0.2321 | -0.6922 | 0.2006 | False | Tested, not deployed |
| Urea_kg_ac | f | ORACLE_ONLY: (a) + inseason | ORACLE_ONLY_rain_inseason+ORACLE_ONLY_temp_inseason | 171 | 16.6895 | -0.038 | 0.6105 | 0.097 | 1.1042 | True | Tested, not deployed (ORACLE research ceiling) |
| TSP_kg_ac | a | deployed | deployed_base | 140 | 8.2632 | 0.0 | 0.0 | 0.0 | 0.0 | False | Deployed Base |
| TSP_kg_ac | b | + policy_ban | policy_ban | 140 | 8.3037 | -0.0049 | 0.0405 | -0.1407 | 0.2235 | False | Tested, not deployed |
| TSP_kg_ac | c | + rain_pre, temp_pre | rain_pre+temp_pre | 140 | 8.3345 | -0.0086 | 0.0713 | -0.0531 | 0.2086 | False | Tested, not deployed |
| TSP_kg_ac | d | + rain_clim, temp_clim | rain_clim+temp_clim | 140 | 8.2665 | -0.0004 | 0.0033 | -0.0252 | 0.0273 | False | Tested, not deployed |
| TSP_kg_ac | e | + policy_ban, rain_pre, temp_pre | policy_ban+rain_pre+temp_pre | 140 | 8.312 | -0.0059 | 0.0488 | -0.1755 | 0.2874 | False | Tested, not deployed |
| TSP_kg_ac | f | ORACLE_ONLY: (a) + inseason | ORACLE_ONLY_rain_inseason+ORACLE_ONLY_temp_inseason | 140 | 8.2176 | 0.0055 | -0.0456 | -0.369 | 0.307 | False | Tested, not deployed (ORACLE research ceiling) |
| MOP_kg_ac | a | deployed | deployed_base | 151 | 5.2334 | 0.0 | 0.0 | 0.0 | 0.0 | False | Deployed Base |
| MOP_kg_ac | b | + policy_ban | policy_ban | 151 | 5.3621 | -0.0246 | 0.1286 | 0.059 | 0.1884 | True | Tested, not deployed |
| MOP_kg_ac | c | + rain_pre, temp_pre | rain_pre+temp_pre | 151 | 5.3045 | -0.0136 | 0.0711 | 0.0169 | 0.123 | True | Tested, not deployed |
| MOP_kg_ac | d | + rain_clim, temp_clim | rain_clim+temp_clim | 151 | 5.2808 | -0.0091 | 0.0474 | 0.008 | 0.0895 | True | Tested, not deployed |
| MOP_kg_ac | e | + policy_ban, rain_pre, temp_pre | policy_ban+rain_pre+temp_pre | 151 | 5.6435 | -0.0784 | 0.4101 | 0.227 | 0.5673 | True | Tested, not deployed |
| MOP_kg_ac | f | ORACLE_ONLY: (a) + inseason | ORACLE_ONLY_rain_inseason+ORACLE_ONLY_temp_inseason | 151 | 5.247 | -0.0026 | 0.0136 | -0.0229 | 0.052 | False | Tested, not deployed (ORACLE research ceiling) |
| Labour_days_ac | a | deployed | deployed_base | 172 | 1.8389 | 0.0 | 0.0 | 0.0 | 0.0 | False | Deployed Base |
| Labour_days_ac | b | + policy_ban | policy_ban | 172 | 1.843 | -0.0022 | 0.0041 | -0.0021 | 0.0105 | False | Tested, not deployed |
| Labour_days_ac | c | + rain_pre, temp_pre | rain_pre+temp_pre | 172 | 1.8398 | -0.0005 | 0.0009 | -0.0606 | 0.0671 | False | Tested, not deployed |
| Labour_days_ac | d | + rain_clim, temp_clim | rain_clim+temp_clim | 172 | 1.8426 | -0.002 | 0.0037 | -0.0234 | 0.0298 | False | Tested, not deployed |
| Labour_days_ac | e | + policy_ban, rain_pre, temp_pre | policy_ban+rain_pre+temp_pre | 172 | 1.8439 | -0.0028 | 0.0051 | -0.0545 | 0.0689 | False | Tested, not deployed |
| Labour_days_ac | f | ORACLE_ONLY: (a) + inseason | ORACLE_ONLY_rain_inseason+ORACLE_ONLY_temp_inseason | 172 | 1.8913 | -0.0285 | 0.0525 | 0.0224 | 0.0919 | True | Tested, not deployed (ORACLE research ceiling) |
| Wage_rate | a | deployed | deployed_base | 168 | 193.8402 | 0.0 | 0.0 | 0.0 | 0.0 | False | Deployed Base |
| Wage_rate | b | + policy_ban | policy_ban | 168 | 236.0923 | -0.218 | 42.2521 | 32.1079 | 50.4184 | True | Tested, not deployed |
| Wage_rate | c | + rain_pre, temp_pre | rain_pre+temp_pre | 168 | 192.8428 | 0.0051 | -0.9974 | -10.6229 | 9.4342 | False | Tested, not deployed |
| Wage_rate | d | + rain_clim, temp_clim | rain_clim+temp_clim | 168 | 199.0666 | -0.027 | 5.2265 | -1.1833 | 12.6699 | False | Tested, not deployed |
| Wage_rate | e | + policy_ban, rain_pre, temp_pre | policy_ban+rain_pre+temp_pre | 168 | 235.188 | -0.2133 | 41.3478 | 30.1002 | 52.8066 | True | Tested, not deployed |
| Wage_rate | f | ORACLE_ONLY: (a) + inseason | ORACLE_ONLY_rain_inseason+ORACLE_ONLY_temp_inseason | 168 | 197.6989 | -0.0199 | 3.8587 | -5.1717 | 13.4409 | False | Tested, not deployed (ORACLE research ceiling) |
