# Development attempts of the validator

Four runs of `validate/validate_extension.py` came before the recorded one (`results/extension-validation.json`). Each ran on the same first outputs, with network denied, outside the heavy-job queue (about 39 s each). They are kept as written.

| Attempt | Result | What it showed | Change made afterwards |
|---|---|---|---|
| `attempt-01` | 4 of 168 checks failed; 19 of 19 corruptions rejected | The producer's calibration ratios equal the validator's times 1.96 / 1.959964: the producer reads PROTOCOL.md's "1.96" as the normal quantile, and its sd divisor is n - 1, which PROTOCOL.md leaves open. Through this, 1,790 of 23,839 per-system values and 289 of 1,296 cohort values differed; one more cohort value differed for the reason under attempt 2. The re-simulation's Welch ratio was not finite on 9 systems: in a trial where every stratum's labels agree, every variance term is 0. The run stores a Welch width of 0 in its 45 such trials. | The validator computes both constants and both divisors, compares under the reading the producer follows, and checks that every decision is the same under all four. Its own Welch interval has width 0 when every term is 0. |
| `attempt-02` | 1 of 170 checks failed; 19 of 19 rejected | Only the deployable-remedy list differed, because the validator wrote remedy names in a different format from the one it read. | Names compared in the remedy-key format; two corruption tests added (a slice swapped between systems, an allocation edited). |
| `attempt-03` | all 170 passed; 21 of 21 rejected | The family bootstrap matched within 0.002 under both averaging readings. | The closest reading is recorded; one comment trimmed. |
| `attempt-04` | all 170 passed; 21 of 21 rejected | Family bootstrap closest under the pooled reading (largest endpoint difference 0.0004). | The output now lists the sha256 of every validator file. |

The comparison tolerances in `validate/compare_producer.py` were written before attempt 1 and were not changed.

`validate_extension.pre-read.py.txt` is `validate/validate_extension.py` as it was when the checks were final (sha256 `e6a81c06eed92fb557e39ae41c390c3e153b0206a0673a92bc54c75da1bcd47c`). The agent then read the study scripts for the clean rerun. `validate_extension.post-read.diff` is the one edit made after that; it changes only the independence note written into the record.
