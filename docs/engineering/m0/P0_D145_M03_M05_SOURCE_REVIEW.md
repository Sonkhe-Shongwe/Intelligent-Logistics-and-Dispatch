# D-145 | M03–M05 staged source preparation

30 November 2026. D-145 and D-143. Accepted M01/M02 C2 source 277463119f44888ad61901fbe9a658fbb0d3ce74; actual receipt [C2](P0_D145_M01_M02_C2_RECEIPT.json), disarm 7f067046c528fd2476e2e1035dd78d741c5f171a. Native D-144 hold retained. P0.12 NOT_RUN.

## Source-only checkpoint

Branch qa/p0-12-managed-m03-m05-d145-20261130, source 9aa0e0bee155bac9e97ebf366b7fa59c2a920ff9, tree 9bf62f9c097024793593c831f95271eed57bf262, 211 blobs (208 accepted C2 unchanged, three additions):
- `proofs/m0/managed-d145/Baseline.cs` 46c922d4ea88f78128bf0a2afc59dde0d28a1338
- `proofs/m0/managed-d145/Baseline.csproj` 6d69d432e89bc836f5554720983773e4bc26616d
- `proofs/m0/managed-d145/independent_validator.py` cd4c40acc3f9079c74d8d71d5239239c808106e2

M03 C# BCL-only candidate uses separate entry point and the immutable S25 fixture; no witness seed. FIFO uses priority/stable ID and first feasible vehicle/position. CHEAPEST selects globally least incremental directed metres within each priority tier, with deterministic vehicle/position/job ID tie-break. Both enforce eligibility, directed valid cells, four capacity dimensions, windows, return, stock, unique base resources and mandatory service before usable status. Three paired repeats (alternating order on second pair); 100000 candidate evaluation cap, 5s per search, 10s total worker target. Baseline chooses no global optimality claim. Source includes explicit depot endpoints, snapshot/matrix/rules/cost/lot and synthetic lock identifiers, served/unserved list and metrics. No source execution or C# build observed.

M04 separate Python stdlib validator parses fixture bytes independently, does not invoke C# route evaluator; validates explicit plan revisions, resources, directed legs, four-dimensional capacity, remaining load, time, stock, partition and claims. Negative case source contains 24 distinct rejection checks (count subject to actual execution), based on actual active route rather than providing a witness to the baseline. Exact original J03 empty eligibility, J02 mass/case, independent fixed valid witness, explicit cycle/invalid native-equivalent status and timeout/cancel incumbent semantics still require closure; existing generic active-route mutations do not replace them. All negative reasons must be frozen before activation and checked against observed results. No Python syntax/runtime evidence yet.

## Remaining before activation

Complete M04 exact original fixture mutations and independent valid witness separate from baseline. Review explicit reason for every unserved job and compare deterministic objective across repeats. Complete M05 measured validation/total timing, host memory/CPU/headroom and process cleanup, bounded timeout/cancel with/without validated incumbent, exact input/output digests and median/range. Prepare adapted C2 offline framework controller with unchanged SDK/tool hashes, empty sources/fallback/package graph and exact two-file compile gate; run syntax gates and independently review source and workflow before any fresh one-use activation. No native acquisition, additional dependency, paid use, owner-device change or M1. Source-only branch has no workflow or marker. M03/M04 runtime NOT_RUN, M05 pending, no native credit. D-143 correction autonomy applies.
