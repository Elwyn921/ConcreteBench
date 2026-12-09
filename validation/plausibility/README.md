# Plausibility marks: design and validation

The plausibility marks (`agg_density_implied`, `flag_volume_impossible`, `flag_agg_density_atypical`,
`flag_aggregate_packing`, `flag_wb_atypical`; definitions in `docs/SCHEMA.md`; unchanged since release 1.0.0) went
through three versions of the rules and three validation rounds. In each round a stratified sample of tests was checked
by hand against the original files, under a decision rule written down before the sample was drawn. All three samples are here, every row with its evidence.

**Final choice.** Version 3 of the rules. `load_tests` drops `flag_volume_impossible` and `flag_aggregate_packing` by
default (round 3: 0 of 73 judged tests plausible); `flag_agg_density_atypical` and `flag_wb_atypical` are hints.

**How a test was judged** (all rounds). *Impossible*: positive evidence of an error (the source contradicts itself, a
column shift, a summary row, values that cannot be kg/m³) or values verified in the original that no real material fits.
*Plausible*: the record is not shown to be impossible (a real mix, possibly unusual, or a row the mark reads wrongly).
*Cannot judge*: neither. The decision rules count plausible tests among the judged ones (impossible + plausible).
Intervals are Clopper–Pearson 95 %. Within each stratum the sample takes one test per deposit per round, so that small
deposits are represented; tests sampled in an earlier round are not drawn again.

| Round | Rules | Seed | Sample | Plausible among judged filter candidates | Decision |
|---|---|---|---|---|---|
| 1 | version 1 | 20261127 | 80 flagged + 40 unflagged | 8 / 61 = 13.1 % (5.8–24.2 %) | no default filter; rules revised |
| 2 | version 2 | 20261128 | 110 marked + 40 unflagged | 8 / 66 = 12.1 % (5.4–22.5 %) | no default filter; one rule revised |
| 3 | version 3 | 20261129 | 80 marked + 20 unflagged | 0 / 73 = 0 % (0–4.9 %) | two marks filtered by default |

## Version 1 and round 1

Five flags, all built on absolute volume with specific-gravity ranges for every column, aggregates included (coarse
2.2–3.0, fine 2.1–3.0): `flag_volume_overfill` (the masses do not fit in 1.02 m³ even at the highest SGs),
`flag_volume_underfill` (a complete mix fills less than 0.88 m³ even at the lowest SGs), `flag_aggregate_packing` (one
aggregate fraction above 2,000 kg/m³), `flag_wb_implausible` (w/b outside 0.10–1.5) and `flag_fc_implausible` (fc ≤ 0,
> 350 MPa, or < 0.5 MPa at 1 d or later). Four of them (all but w/b) were candidates for a default filter; the rule fixed
beforehand was at most 5 % plausible.

Sample: 80 flagged default tests, stratified by flag and by deposit, and 40 unflagged tests. Values as they were before
the corrections of 1.0.0.

| Stratum | Impossible | Plausible | Cannot judge | Sampled |
|---|---|---|---|---|
| overfill | 27 | 2 | 1 | 30 |
| underfill | 16 | 3 | 6 | 25 |
| aggregate packing | 10 | 0 | 0 | 10 |
| w/b | 9 | 2 | 0 | 11 |
| fc | 0 | 3 | 1 | 4 |
| **all flagged** | **62** | **10** | **8** | **80** |

Unflagged controls: 29 without issue, 3 doubtful (mixes that overfill at typical SGs but not at the highest, which the
lenient bound lets pass), 8 incomplete.

10 of 80 flagged tests (12.5 %, 6.2–21.8 %) were real mixes; for the four candidate flags, 8 of 61 judged (13.1 %), above
the 5 % fixed beforehand. They came from four mechanisms, each a material that the normal ranges call impossible:

- heavyweight aggregate: one deposit with 61 overfilled rows in two designs, whose aggregate would need an SG of
  4.28–4.32 (barite / magnetite range);
- lightweight coarse aggregate: one article's low-density series (implied coarse SG 0.64–0.65 in five designs, next to a
  normal series at 2.65 in the same article);
- lean mixes with w/c 1.7–2.2 and 4–6 MPa;
- a weak, ambient-cured geopolymer paste (0.38 MPa at 7–28 d, 0.76 at 42 d in the same series), the only rows of the fc
  flag.

The sample also showed parse errors (copper slag used as sand mapped to `slag`; a fly-ash column holding fine aggregate;
summary-statistics rows released as tests). They and the problems found by two follow-up checks (the source's own w/b
against `wb`, in `../wb_consistency/`; replacement series and type labels) are corrected in 1.0.0
([KNOWN_ISSUES.md](../../docs/KNOWN_ISSUES.md#10-column-meaning-that-differs-by-source), section 10).

## Version 2: why and what changed

Round 1 showed that the aggregate density decides most flags and that an unusual aggregate and an error look the same.

- Report a physical quantity instead of judging the aggregate: `agg_density_implied` is the density the aggregate must
  have for the mix to fill 1 m³ with 2 % air.
- Call a row impossible only when no aggregate of any density explains it: (a) the non-aggregate part alone overfills,
  (b) the aggregate would need an SG above 5.5 with no air, (c) a complete mix would need an aggregate SG below 0.5 with
  10 % air and the bulkiest non-aggregate SGs, (d) a complete paste fills less than 0.88 m³.
- A density outside the normal range becomes a hint (`flag_agg_density_atypical`, implied SG outside 2.1–3.0).
- Packing: rows consistent with a heavy aggregate (implied SG 3.0–5.5) are exempt.
- No strength rule; the w/b rule stays as a hint.
- Decision rule for round 2: the two candidate filter marks become default filters only if at most 5 % of their judged
  sample is plausible; otherwise all marks are hints.

## Round 2

Sample from the default tests of the rebuilt 1.0.0 release, excluding the 120 tests of round 1: 50 tests with
`flag_volume_impossible`, 30 with `flag_aggregate_packing`, 20 with `flag_agg_density_atypical`, 10 with
`flag_wb_atypical`, 40 unflagged.

| Stratum | Impossible | Plausible | Cannot judge | Sampled |
|---|---|---|---|---|
| `flag_volume_impossible` | 42 | 8 | 0 | 50 |
| `flag_aggregate_packing` | 16 | 0 | 14 | 30 |
| **filter candidates together** | **58** | **8** | **14** | **80** |
| `flag_agg_density_atypical` | 8 | 5 | 7 | 20 |
| `flag_wb_atypical` | 7 | 2 | 1 | 10 |

Unflagged controls: 27 without issue, 13 incomplete; none impossible.

8 of the 66 judged tests of the two filter candidates were plausible (12.1 %, 5.4–22.5 %), above 5 %: no default filter.

All eight came from one reading of version 2: a `mortar` or `UHPC` row whose two aggregate columns are both empty counted
as a paste, so rule (d) marked rows whose aggregate exists but is not in the columns. Five were rows of Mendeley
2myr3k8n4g whose aggregate is in `notes` after correction A1, three were rows of Mendeley 7wk5nd9jz8 whose source names
an aggregate but gives no amount.

Packing tests all close in volume with normal aggregate density; the question is whether one sand fraction can fill the
volume share it implies. Above 0.80 of the volume it cannot (16 tests); between 0.75 and 0.80 it depends on a grading the
sources do not give (14 tests).

`flag_agg_density_atypical` marked real unusual mixes (recycled-aggregate concrete whose water includes the aggregate's
absorbed water, a lightweight-aggregate series, a heavyweight series) as often as errors; `flag_wb_atypical` marked mostly
errors and some lean mixes. Round 2 found no further parse errors.

## Version 3: why and what changed

One change, aimed at the reading that produced the eight plausible tests of round 2:

- A row whose `coarse_agg` and `fine_agg` are both NA (not reported) is an **incomplete** mix, whatever its family.
- A **paste** is a row whose `coarse_agg` and `fine_agg` are both reported as 0.
- Every clause that needs a complete mix ((c), (d), `agg_density_implied`, and through it `flag_agg_density_atypical` and
  the packing exemption) follows this definition.

All other rules, specific gravities, air contents and thresholds are those of version 2. The change, the sample design,
the packing judging rule and the decision rule were written down before version 3 was computed.

Effect on the release (rows): `flag_volume_impossible` 744 → 420; `flag_agg_density_atypical` 4,933, `flag_aggregate_packing`
52 and `flag_wb_atypical` 49 unchanged; no value changes. The 324 rows that lost the mark are 28 rows of Mendeley
2myr3k8n4g (aggregate in `notes`, correction A1), 30 rows of Mendeley 7wk5nd9jz8 (aggregate named, amount not given) and
the 266 rows of the cement-paste file of Mendeley vcnngh2nch (family `mortar`, no aggregate column in that file).
Round 2 had judged four of these vcnn tests impossible (cement and water fill 0.35–0.43 m³ per m³); under version 3 they
are incomplete and not marked. In the round-2 sample, version 3 still marks 38 of the 50 `flag_volume_impossible`
tests, all 38 judged impossible.

## Round 3

Population: default tests of the rebuilt release (before the new filter), excluding the 270 tests of rounds 1 and 2.
Each `flag_volume_impossible` test is assigned to the first of the rules (a)–(d) that holds. Strata: packing 20,
(c) and (d) up to 15 each, (a) and (b) the remainder of 70; 20 unflagged controls. Where a stratum's population was
smaller than its share, the whole population was taken.

| Stratum | Population | Deposits | Impossible | Plausible | Cannot judge | Sampled |
|---|---|---|---|---|---|---|
| `flag_volume_impossible` (a) non-aggregate part overfills | 12 | 2 | 12 | 0 | 0 | 12 |
| `flag_volume_impossible` (b) aggregate SG > 5.5 needed | 100 | 3 | 28 | 0 | 0 | 28 |
| `flag_volume_impossible` (c) aggregate SG < 0.5 needed | 205 | 1 | 15 | 0 | 0 | 15 |
| `flag_volume_impossible` (d) paste underfills | 38 | 2 | 15 | 0 | 0 | 15 |
| `flag_aggregate_packing` | 10 | 1 | 3 | 0 | 7 | 10 |
| **filter candidates together** | **365** | | **73** | **0** | **7** | **80** |

Unflagged controls: 14 without issue, 6 incomplete (water, binder or aggregate not reported); none impossible.

| | Plausible among judged | 95 % interval | Worst case: cannot judge counted as plausible |
|---|---|---|---|
| both marks | 0 / 73 | 0–4.9 % | 7 / 80 = 8.8 % (3.6–17.2 %) |
| `flag_volume_impossible` | 0 / 70 | 0–5.1 % | 0 / 70 |
| `flag_aggregate_packing` | 0 / 3 | 0–70.8 % | 7 / 10 |

**Decision.** 0 % plausible among the judged tests, within the 5 % fixed beforehand: `load_tests` drops
`flag_volume_impossible` and `flag_aggregate_packing` by default (`drop_flags=` turns this off).

**What the rules caught, by rule.** (a) mixes whose cement, SCMs and water alone exceed 1 m³ (Mendeley czb7ww5pkz,
Zenodo 18080351). (b) geopolymers with 445–1,000 kg/m³ of activator next to 1,630–1,725 kg/m³ of aggregate (Zenodo
17315848); mixes where the source lists the same quartz sand both as powder and as fine aggregate (Mendeley 7wk5nd9jz8);
amounts converted from ratios that leave 0.07–0.11 m³ for 556–612 kg of sand (Mendeley czb7ww5pkz). (c) the mortar file of
Mendeley vcnngh2nch, whose rows fill 0.12–0.18 m³ although the same file's other rows are kg/m³. (d) geopolymer concretes
whose aggregates the source compilation gives as 0 (Mendeley 7ns5bvy6ry), and pastes without units in Mendeley 2myr3k8n4g.

**Why packing has many "cannot judge".** After rounds 1 and 2, the packing population left 10 tests, all lean mortars of
one deposit (SustainableConcrete). Seven have 2,001–2,083 kg/m³ of sand, 0.755–0.786 of the volume at SG 2.65: possible
only for a very well graded sand, and the source gives no grading or density. The three judged impossible have
2,329 kg/m³ (0.879 of the volume). Across rounds 2 and 3, 40 of the 46 packing default tests were checked: 19 impossible,
21 cannot judge, none plausible.

**Coverage.** The marked tests sit in few deposits (13 deposits carry `flag_volume_impossible`, 4 carry
`flag_aggregate_packing`), so each stratum covers one to three deposits, and rule (c) only one. The intervals describe
these deposits.

**New source issues seen in round 3** (recorded, values unchanged): Mendeley 7wk5nd9jz8 lists one quartz sand as both
quartz powder and fine aggregate in some rows, and one row has 465 kg/m³ of water; Mendeley czb7ww5pkz has mixes of
binder and water above 1 m³ with no aggregate and amounts converted from ratios; the mortar file of Mendeley vcnngh2nch is
not in kg/m³; the paste rows of Mendeley 2myr3k8n4g give no units.

## Files

- `round1_sample.csv`: `sample_id`, `stratum` (round-1 flag), `record_id`, `deposit_id`, `material_family`,
  `released_values_round1` (values as released before the 1.0.0 corrections), `V_min` / `V_max` (volume at the highest /
  lowest SGs), `original_file`, `original_cells` (cells of the matched original row whose values equal released values,
  keyed by the original header), `header_unit`, `judgement`, `reason`, `change_in_1_0_0` (rows corrected or removed since).
- `round2_sample.csv`: `sample_id`, `stratum` (mark), `record_id`, `deposit_id`, `material_family`, `released_values`,
  `agg_density_implied`, `V_lo` / `V_hi` (non-aggregate volume at the highest / lowest SGs), `impossible_rule` (which of
  the rules a–d applies, version 2), `original_file`, `original_cells`, `judgement`, `reason`.
- `round3_sample.csv`: as round 2, with `stratum` naming the mark and, for `flag_volume_impossible`, the first rule that
  holds; `impossible_rules` lists every rule (a–d, version 3) that holds.

For the article-table sources, the "original" is the transcription of the article's table. Some originals were not
located by file (a docx table, compiled public tables); those rows were checked by hand or are marked as not located.
