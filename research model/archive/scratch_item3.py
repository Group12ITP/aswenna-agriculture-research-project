"""Item 3: TSP covered-point counts for DL vs Tree from separate residuals."""
import numpy as np

dl_tsp = [
    (2015, 27, 1.000), (2016, 29, 1.000), (2017, 31, 1.000), (2018, 32, 0.969),
    (2019, 16, 0.938), (2020, 15, 0.267), (2021,  8, 0.500), (2022,  7, 0.857),
    (2023, 30, 0.700), (2024, 34, 0.971), (2025, 17, 1.000)
]
tree_tsp = [
    (2015, 27, 1.000), (2016, 29, 1.000), (2017, 31, 0.968), (2018, 32, 0.969),
    (2019, 16, 0.938), (2020, 15, 0.333), (2021,  8, 0.375), (2022,  7, 0.857),
    (2023, 30, 0.700), (2024, 34, 1.000), (2025, 17, 1.000)
]

dl_total   = sum(n for _, n, _ in dl_tsp)
dl_cov_pts = sum(round(n*c) for _, n, c in dl_tsp)
tr_total   = sum(n for _, n, _ in tree_tsp)
tr_cov_pts = sum(round(n*c) for _, n, c in tree_tsp)

print("Item 3: TSP covered points (DL vs Tree, SEPARATE residuals)")
print(f"  DL   TSP: covered={dl_cov_pts}  total={dl_total}  nested_cov={dl_cov_pts/dl_total:.4f}")
print(f"  Tree TSP: covered={tr_cov_pts}  total={tr_total}  nested_cov={tr_cov_pts/tr_total:.4f}")
print()
print("  Both totals=246 (same valid rows), but covered counts differ:")
print(f"    DL covered={dl_cov_pts}   Tree covered={tr_cov_pts}")
print()
print("  Per-fold comparison:")
print(f"  {'Year':>6}  {'n_te':>5}  {'DL_cov':>8}  {'Tree_cov':>9}  same?")
for (y, n, dc), (_, _, tc) in zip(dl_tsp, tree_tsp):
    same = "YES" if abs(dc - tc) < 0.001 else "DIFF"
    print(f"  {y:>6}  {n:>5}  {dc:>8.3f}  {tc:>9.3f}  {same}")
print()
print("Years where DL and Tree fold_cov differ: 2017 (DL=1.000 Tree=0.968),")
print("2020 (DL=0.267 Tree=0.333), 2021 (DL=0.500 Tree=0.375), 2024 (DL=0.971 Tree=1.000)")
print("Confirms: DL and Tree use SEPARATE residuals, not the same array.")
