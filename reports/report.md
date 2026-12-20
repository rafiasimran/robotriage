# Robot cell triage report: 13 Dec 2026 – 19 Dec 2026

Log lines read: 4,147 · unreadable lines skipped: 10 · stoppages found: 43 · total downtime: 6 h 12 min

## Fix these first

Ranked by production time lost. Downtime of follow-on faults is counted under the fault that caused them.

| # | Fault | Where | Times | Downtime | of which caused on other machines |
|---|---|---|---|---|---|
| 1 | E-GRIP-01 Gripper vacuum below threshold | R2 | 24 | 2 h 8 min | – |
| 2 | E-PWR-01 Supply voltage dip | PLC | 2 | 1 h 44 min | 1 h 38 min |
| 3 | E-JNT-03 Joint 3 over-temperature | R4 | 3 | 1 h 22 min | – |
| 4 | E-CONV-01 Conveyor jam | CV1 | 3 | 26 min | – |
| 5 | E-COLL-01 Collision detected | R1 | 1 | 25 min | – |

**First checks for E-GRIP-01 (Gripper vacuum below threshold):**

- Inspect and replace the suction cup
- Leak-test the vacuum line
- Clean the ejector filter

## One cause, many alarms

- **Tue 15 Dec 14:00:46**: E-PWR-01 Supply voltage dip on PLC was followed within 2.9 s by R1 (E-COMM-02), R4 (E-COMM-02), R3 (E-COMM-02). Treat it as one problem: 51 min of downtime in total.
- **Fri 18 Dec 22:04:44**: E-PWR-01 Supply voltage dip on PLC was followed within 3.7 s by R4 (E-COMM-02), R1 (E-COMM-02), R3 (E-COMM-02). Treat it as one problem: 53 min of downtime in total.

### Which faults spread, learned from this log

Chains above are started by the list in knowledge.py. This table checks that list against the log: how often each fault was followed by a stop on another machine within seconds, compared with chance.

| Fault | Times | Followed by another stop | Lift over chance | Spreads? | In knowledge.py |
|---|---|---|---|---|---|
| E-PWR-01 Supply voltage dip | 2 | 2 | 1312.2x | yes | yes |
| E-COMM-02 Fieldbus timeout | 6 | 0 | 0.0x | no | yes |

## Getting worse

- **R2 E-GRIP-01 Gripper vacuum below threshold**: 6 times in the first half of the period, 18 in the second half. Likely: worn suction cup. Plan maintenance before it turns into a long stop.

## Availability, time between failures and time to repair

| Machine | Available | Stops | Mean time between failures | Mean time to repair |
|---|---|---|---|---|
| CV1 | 99.7 % | 3 | 55.8 h | 8.8 min |
| PLC | 99.9 % | 2 | 83.9 h | 3.2 min |
| R1 | 99.4 % | 4 | 41.7 h | 15.4 min |
| R2 | 98.7 % | 24 | 6.9 h | 5.4 min |
| R3 | 99.7 % | 4 | 41.8 h | 8.3 min |
| R4 | 98.8 % | 6 | 27.7 h | 19.3 min |
