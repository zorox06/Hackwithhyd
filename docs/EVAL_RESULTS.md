# Evaluation

Local rules on 2026-12-17, with an empty in-process eval-sandbox for each pass. Both runs use the same ordered 60 synthetic cases. Only the memory run receives earlier ground-truth corrections after scoring. No demo seeds, Groq or hosted Hindsight participate.

| Metric | Off | On |
|---|---:|---:|
| Exact agreement | 60.0% | 91.7% |
| False positives | 100.0% | 20.0% |
| Pairwise consistency | 100.0% | 80.2% |
| Cited decisions | 0.0% | 65.0% |
| Edits needed | 40.0% | 8.3% |
| Review steps | 84 | 65 |

![Rolling ten-case agreement](learning.png)

False positives count personal labels on benign fields. Consistency compares every pair with the same review scope. A citation means a scoped, active precedent was available. Steps count one review per case plus one correction per mismatch. These are simulated actions, not measured time.

The fixture deliberately repeats conventions across related tables. Agreement on these labels cannot establish real-world accuracy. Consistency can fall when a steward corrects an initially consistent mistake. The first encounter with each pattern has no prior example.

Misses with memory on — GOV-301, GOV-303, GOV-308, GOV-310, GOV-311

Misses with memory off — GOV-301, GOV-303, GOV-308, GOV-310, GOV-311, GOV-313, GOV-315, GOV-320, GOV-322, GOV-323, GOV-325, GOV-327, GOV-332, GOV-334, GOV-335, GOV-337, GOV-339, GOV-344, GOV-346, GOV-349, GOV-351, GOV-356, GOV-358, GOV-359
