# JC EdgeLink SRE service indicators and objectives

These proposed objectives apply to the local lab. This document defines targets and collection methods. No experimental results have been measured. Use the [PRD experiment protocol](00-PRD.md#experimental-goals-and-success-criteria), [topology timing](02-NETWORK-TOPOLOGY.md#ospf-timing-and-acceptance) and [evidence design](adr/0004-observability.md).

## Timeline and indicators

Use a common elapsed host timebase in seconds. Record UTC timestamps for correlation, source timestamps and probe sequence numbers. Record t0 when the authorized fault action is confirmed applied and t1 when re-enabling the interface succeeds. Report snapshot observation times and sampling resolution alongside measured durations.

| SLI | Formula and source | Proposed SLO or success rule |
| --- | --- | --- |
| Data-plane availability | 100 × successful eligible probe slots / eligible slots, in percent, per ordered Edge pair. Source: probe schedule and result records. | At least 99.9% per pair in the rolling normal-service evaluation window. The separate 60-second baseline requires 100% success. |
| Fault detection | First observed carrier-down or affected neighbor loss of Full minus t0, in seconds. Source: link observations and OSPF snapshots. Record which signal was observed. | At most 30 s per trial. Report the observed signal. The 8 s dead interval covers hello loss and remains distinct from the observed detection objective. |
| OSPF route convergence | First complete route observation showing all affected Edge prefixes installed on the surviving path at the relevant routers minus t0, in seconds. Source: adjacency and routing-table snapshots. | Confirm the expected routes before restoration. Report observed duration and sampling resolution. |
| Adjacency restoration | First complete snapshot showing Full at both ends of the restored link minus t1, in seconds. Source: restore event and adjacency snapshots. | At most 20 s in every trial. Confirm all three adjacencies are Full before the final baseline. |
| Service recovery | Per pair, t_recovered − t0 in seconds. Start at confirmed fault injection. Set t_recovered to the dispatch time of the first of five consecutive successful scheduled probes dispatched at or after t0. Confirm only when the fifth successful reply is recorded. Source: injection event and timestamped probe sequence. | The first dispatch must be within 60 s of t0 and the full streak must be confirmed before restoration. A failed or missing slot breaks the streak. |
| Fault-window probe loss | 100 × failed observed probes / observed probes, in percent, per pair. Source: scheduled probe outcomes. Report missing slots separately. | Report each pair and the worst pair for each trial. The service recovery SLO governs timing. |
| Probe RTT p50/p95/p99 | Subtract send time from reply receipt on the same Edge monotonic clock, in milliseconds. Sort the n successful RTTs and use ranks ceil(0.50n), ceil(0.95n), and ceil(0.99n), indexed from 1. Source: timestamped, sequence-matched probe replies. | Report per pair and phase with sample count. No latency target proposed. |
| Probe jitter | Mean absolute RTT difference between adjacent scheduled slots that both succeeded, in milliseconds. Divide the sum of absolute differences by the number of qualifying slot pairs. Source: the same timestamped probe records. Never bridge failed or missing slots. | Report per pair and phase with qualifying pair count. No jitter target proposed. |

A timeout or explicitly failed probe counts as loss. Missing observation is tracked separately from an observed failure. Report loss, RTT and jitter separately for baseline, fault and restoration phases, and label metrics with no samples as unevaluable.

Never substitute a routing event or adjacency result for service recovery. Where sequence or timestamp evidence is incomplete, report the indicator as unevaluable and retain the available data. A deadline miss proven by complete evidence is a failure even if the run later aborts.

```mermaid
flowchart LR
    fault["Confirmed injection t0"] --> first["First successful dispatch within 60 s"]
    first --> fifth["Fifth consecutive successful reply confirms recovery"]
    fifth --> restore["Re-enable link t1"]
    restore --> full["Full at both ends within 20 s"]
```

## Evaluation windows and error budget

Evaluate the baseline gate separately before each fault and after restoration. Each 60-second baseline must contain 60 successful scheduled slots per ordered pair, at one probe per second with zero failures and no missing records.

Evaluate the availability SLO per ordered pair over a trailing 24-hour window ending at each run report. The denominator N is all scheduled probe slots during declared normal-service periods when the lab is running within that window. Time when the lab is off or outside scheduled normal service is outside coverage. Report observed coverage and N with the score. The numerator is successful eligible slots. Use the unrounded ratio for the verdict. N = 0 is unevaluable, and missing or ambiguous records invalidate the affected window rather than reducing N.

The error budget is 0.1% of eligible slots. Allow at most floor(0.001 × N) failed slots. Remaining budget equals that allowance minus observed eligible failures. A complete window with fewer than 1,000 eligible slots has no whole failed slot available. Report each pair separately.

Exclude intentional disruption only within each predeclared and authorized fault or isolation-check window, starting at confirmed injection and ending when recovery gates pass or the authorized deadline expires, whichever comes first. Keep excluded probes and outcomes in the experiment report. A failed restoration may not extend the exclusion. Any scheduled normal-service slots outside it count toward availability, and a run stopped for safety records its coverage gap and failed or unevaluable experimental verdict.

## Trial plan and evidence

One suite execution consists of one trial per ring link, three trials total. Experimental acceptance requires three consecutive successful suite executions, with nine successful ring-link trials in that streak. Use a fresh healthy 60-second baseline before each trial, observe the fault with the link still down, then restore and collect the final baseline. Apply the [safe-stop rules](03-SECURITY.md#authorization-and-safe-stop). Keep the fault window long enough to evaluate the 60 s recovery limit and its five-probe confirmation, subject to a preauthorized deadline or an earlier abort. Repeat only under authorization and retain all attempts, including failed, aborted or unevaluable executions. Any execution without a pass resets the consecutive-success count.

Record probe slots and outcomes for all six pairs, confirmed fault and restore events, affected routes and neighbor states before, during and after the fault, and snapshots at least once per second around restoration. Use the same cadence for detection and convergence observations. Retain the manifest, route and adjacency evidence, thresholds, per-pair results, worst pair per trial, exclusions, and reasons for incomplete or aborted results. A suite passes only when each prescribed trial meets its applicable criteria and evidence is complete, including the required isolation check before its trials. The [PRD](00-PRD.md#experimental-goals-and-success-criteria) defines three link trials and healthy baselines per suite. The proposed repetition gate, availability SLO, detection objective and descriptive latency metrics add evaluation criteria without changing the accepted routing or evidence architecture.
