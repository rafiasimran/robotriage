# Robot cell triage report: 03 Dec 2026 – 09 Dec 2026

Log lines read: 4,163 · unreadable lines skipped: 10 · stoppages found: 47 · total downtime: 32 h 25 min

## Fix these first

Ranked by production time lost. Downtime of follow-on faults is counted under the fault that caused them.

| # | Fault | Where | Times | Downtime | of which caused on other machines |
|---|---|---|---|---|---|
| 1 | E-PWR-01 Supply voltage dip | PLC | 2 | 27 h 27 min | 1 h 34 min |
| 2 | E-GRIP-01 Gripper vacuum below threshold | R2 | 26 | 2 h 28 min | – |
| 3 | E-JNT-03 Joint 3 over-temperature | R4 | 3 | 1 h 22 min | – |
| 4 | E-CONV-01 Conveyor jam | CV1 | 3 | 29 min | – |
| 5 | E-COLL-01 Collision detected | R1 | 1 | 25 min | – |

**First checks for E-PWR-01 (Supply voltage dip):**

- Compare the time with other machines starting up
- Check cabinet terminals and supply logs

## One cause, many alarms

- **Sat 05 Dec 06:03:10**: E-PWR-01 Supply voltage dip on PLC was followed within 1.9 s by R4 (E-COMM-02), R3 (E-COMM-02), R1 (E-COMM-02). Treat it as one problem: 51 min of downtime in total.
- **Tue 08 Dec 22:01:04**: E-PWR-01 Supply voltage dip on PLC was followed within 2.2 s by R1 (E-COMM-02), R4 (E-COMM-02), R3 (E-COMM-02). Treat it as one problem: 26 h 36 min of downtime in total.

### Which faults spread, learned from this log

Chains above are started by the list in knowledge.py. This table checks that list against the log: how often each fault was followed by a stop on another machine within seconds, compared with chance.

| Fault | Times | Followed by another stop | Lift over chance | Spreads? | In knowledge.py |
|---|---|---|---|---|---|
| E-PWR-01 Supply voltage dip | 2 | 2 | 1241.8x | yes | yes |
| E-COMM-02 Fieldbus timeout | 6 | 0 | 0.0x | no | yes |

## Getting worse

- **R2 E-GRIP-01 Gripper vacuum below threshold**: 5 times in the first half of the period, 21 in the second half. Likely: worn suction cup. Plan maintenance before it turns into a long stop.

## Availability, time between failures and time to repair

| Machine | Available | Stops | Mean time between failures | Mean time to repair |
|---|---|---|---|---|
| CV1 | 99.7 % | 3 | 55.8 h | 9.7 min |
| PLC | 84.6 % | 2 | 71.0 h | 776.7 min |
| R1 | 99.4 % | 4 | 41.7 h | 15.5 min |
| R2 | 98.5 % | 26 | 6.4 h | 5.7 min |
| R3 | 99.7 % | 2 | 83.6 h | 16.5 min |
| R4 | 98.8 % | 10 | 16.6 h | 11.9 min |

## Data notes

- 1 stoppage(s) never ended in this log and are counted up to the last line.
