## khartoum: 42 cells, 3307 usable predicted polygons, grid extent [9, 25] cells
| scheme | partitions | eval polys (min/median) | pool polys (min/median) | buffer cells (median) | n feasible in ALL partitions | eval sets disjoint? (mean Jaccard) |
|---|---|---|---|---|---|---|
| O_original_random_cells | 5 | 1339 / 1713 | 18 / 150 | 18 | [] | False (0.35) |
| A_two_halves_4_directions | 8 | 1462 / 1654 | 385 / 1386 | 2 | [25, 50, 100, 200] | False (0.346) |
| B_spatial_kfold_k4 | 4 | 369 / 707 | 1783 / 2600 | 0 | [25, 50, 100, 200] | True (0.0) |
| B_spatial_kfold_k5 | 5 | 235 / 577 | 1783 / 2729 | 0 | [25, 50, 100, 200] | True (0.0) |
| C_fixed_central_eval_area | 1 | 1524 / 1524 | 1783 / 1783 | 0 | [25, 50, 100, 200] | None (None) |
| S_balanced_strips_k3_EW | 3 | 1069 / 1083 | 905 / 1886 | 8 | [25, 50, 100, 200] | True (0.0) |
| S_balanced_strips_k3_NS | 3 | 946 / 1174 | 1566 / 1567 | 4 | [25, 50, 100, 200] | True (0.0) |
| S_balanced_strips_k4_EW | 4 | 606 / 854 | 1131 / 1830 | 8 | [25, 50, 100, 200] | True (0.0) |
| S_balanced_strips_k4_NS | 4 | 778 / 826 | 1241 / 1825 | 6 | [25, 50, 100, 200] | True (0.0) |

## paris: 48 cells, 2187 usable predicted polygons, grid extent [8, 10] cells
| scheme | partitions | eval polys (min/median) | pool polys (min/median) | buffer cells (median) | n feasible in ALL partitions | eval sets disjoint? (mean Jaccard) |
|---|---|---|---|---|---|---|
| O_original_random_cells | 5 | 695 / 994 | 0 / 0 | 24 | [] | False (0.339) |
| A_two_halves_4_directions | 8 | 156 / 1094 | 75 / 584 | 9 | [25, 50] | False (0.308) |
| B_spatial_kfold_k4 | 4 | 75 / 548 | 655 / 1173 | 7 | [25, 50, 100, 200] | True (0.0) |
| B_spatial_kfold_k5 | 5 | 30 / 665 | 874 / 1063 | 8 | [25, 50, 100, 200] | True (0.0) |
| C_fixed_central_eval_area | 1 | 1016 / 1016 | 655 / 655 | 11 | [25, 50, 100, 200] | None (None) |
| S_balanced_strips_k3_EW | 3 | 660 / 674 | 435 / 587 | 11 | [25, 50, 100, 200] | True (0.0) |
| S_balanced_strips_k3_NS | 3 | 632 / 693 | 536 / 802 | 8 | [25, 50, 100, 200] | True (0.0) |
| S_balanced_strips_k4_EW | 4 | 365 / 538 | 642 / 752 | 12 | [25, 50, 100, 200] | True (0.0) |
| S_balanced_strips_k4_NS | 4 | 483 / 547 | 690 / 1010 | 9 | [25, 50, 100, 200] | True (0.0) |

## hot: 33 cells, 2805 usable predicted polygons, grid extent [79001, 25401] cells
| scheme | partitions | eval polys (min/median) | pool polys (min/median) | buffer cells (median) | n feasible in ALL partitions | eval sets disjoint? (mean Jaccard) |
|---|---|---|---|---|---|---|
| O_original_stratified_random_blocks | 5 | 1489 / 1557 | 988 / 1248 | 0 | [25, 50, 100, 200] | False (0.354) |
| B_leave_one_project_out | 5 | 267 / 367 | 1388 / 2438 | 0 | [25, 50, 100, 200] | True (0.0) |
