# Final research findings

Source snapshot: Motor_Vehicle_Collisions_Crashes.csv; 2,307,963 source rows; 1,274,913 retained collision records for 2017–2025.

363,827 crashes involved an injury among 1,274,896 valid overall injury records.
Overall injury-involving share: 28.54%.

## Annual comparison
Highest reported count: 2018, 231,564 crashes.
Highest injury share: 2024, 43.85% (91,317 valid records).
- 2017 to 2019: total change -19,520; injury-involving change +755; no-injury change -20,264; unknown injury change -11; injury share change +2.13 percentage points.
- 2019 to 2020: total change -98,563; injury-involving change -12,065; no-injury change -86,498; unknown injury change +0; injury share change +7.99 percentage points.
- 2020 to 2025: total change -27,364; injury-involving change +4,064; no-injury change -31,428; unknown injury change +0; injury share change +14.15 percentage points.
- 2017 to 2025: total change -145,447; injury-involving change -7,246; no-injury change -138,190; unknown injury change -11; injury share change +24.28 percentage points.

## Borough comparison
Highest known-borough count: Brooklyn, 283,124 crashes.
Highest known-borough injury share: Brooklyn, 30.09%.
Unknown borough: 421,509 (33.06%). See borough_sensitivity_by_year.csv for the known-only vs all-records comparison.

## Weekday and hour
Highest average frequency: Friday 16:00–16:59, 30.33 crashes per occurrence.
Highest supported injury share: Tuesday 21:00–21:59, 36.25% among 6,130 valid records. Its average crash frequency was 13.04.
Injury share at the highest-frequency time: 27.52%.
- Weekday: 401.93 reported crashes per calendar day with valid time; 28.37% injury involvement among valid injury records.
- Weekend: 352.70 reported crashes per calendar day with valid time; 29.02% injury involvement among valid injury records.

## Geographic coverage
Coordinate screen passed for 1,180,302 crashes (92.58%). Mapped pedestrian or cyclist injury crashes: 118,040 of 124,389 identified combined-category crashes.
Largest combined grid cell: (40.72, -73.99), 1,218 crashes. This is a grid summary, not an intersection or risk estimate.

## Interpretation and limitations
These are reported collisions, not all incidents. The data contain no trips, miles traveled, or road-user exposure denominators. A change in injury share does not establish a change in individual travel risk or its cause. Missing borough, coordinate, time, or injury fields limit their respective comparisons. The 100-record ranking threshold is a descriptive support rule. The coordinate rectangle is a plausibility screen, not an official boundary.

Validation: 45 checks passed. Review intermediate_report_comparison.csv for snapshot or cleaning differences.

## Recorded factors and casualty outcomes
Identified factors were recorded for 986,700 crashes. Factor labels can overlap and do not establish cause.
2,265 crashes had at least one recorded death; 36 have unknown severity under the stated definition.

## Supporting classification
Training records: 1,098,019; held-out 2024–2025 records: 176,877.
- Training prevalence baseline: ROC-AUC 0.500, average precision 0.437, Brier score 0.277.
- Context only: ROC-AUC 0.524, average precision 0.459, Brier score 0.277.
- Context + recorded factors and vehicles: ROC-AUC 0.722, average precision 0.683, Brier score 0.216.
Factors and vehicle labels are retrospective descriptors; results do not establish causal effects or pre-crash risk.

## Geographic comparison
See map_comparison_city.csv and the supported-cell ranking tables for differences between volume and outcome shares. All shares are conditional on reported collisions.