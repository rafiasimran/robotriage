# Robot cell triage report: 22 Dec 2026 – 28 Dec 2026

Log lines read: 4,158 · unreadable lines skipped: 10 · stoppages found: 45 · total downtime: 6 h 19 min

## Fix these first

Ranked by production time lost. Downtime of follow-on faults is counted under the fault that caused them.

| # | Fault | Where | Times | Downtime | of which caused on other machines |
|---|---|---|---|---|---|
| 1 | E-GRIP-01 Gripper vacuum below threshold | R2 | 24 | 2 h 15 min | – |
| 2 | E-PWR-01 Supply voltage dip | PLC | 2 | 1 h 42 min | 1 h 36 min |
| 3 | E-JNT-03 Joint 3 over-temperature | R4 | 3 | 1 h 26 min | – |
| 4 | E-COLL-01 Collision detected | R1 | 1 | 25 min | – |
| 5 | E-CONV-01 Conveyor jam | CV1 | 3 | 19 min | – |

**First checks for E-GRIP-01 (Gripper vacuum below threshold):**

- Inspect and replace the suction cup
- Leak-test the vacuum line
- Clean the ejector filter

## One cause, many alarms

- **Thu 24 Dec 22:00:43**: E-PWR-01 Supply voltage dip on PLC was followed within 3.7 s by R1 (E-COMM-02), R4 (E-COMM-02), R3 (E-COMM-02). Treat it as one problem: 58 min of downtime in total.
- **Sun 27 Dec 14:02:38**: E-PWR-01 Supply voltage dip on PLC was followed within 2.9 s by R4 (E-COMM-02), R1 (E-COMM-02), R3 (E-COMM-02). Treat it as one problem: 44 min of downtime in total.

### Which faults spread, learned from this log

Chains above are started by the list in knowledge.py. This table checks that list against the log: how often each fault was followed by a stop on another machine within seconds, compared with chance.

| Fault | Times | Followed by another stop | Lift over chance | Spreads? | In knowledge.py |
|---|---|---|---|---|---|
| E-PWR-01 Supply voltage dip | 2 | 2 | 1241.8x | yes | yes |
| E-COMM-02 Fieldbus timeout | 6 | 0 | 0.0x | no | yes |

## Getting worse

- **R2 E-GRIP-01 Gripper vacuum below threshold**: 7 times in the first half of the period, 17 in the second half. Likely: worn suction cup. Plan maintenance before it turns into a long stop.

## Availability, time between failures and time to repair

| Machine | Available | Stops | Mean time between failures | Mean time to repair |
|---|---|---|---|---|
| CV1 | 99.8 % | 3 | 55.8 h | 6.4 min |
| PLC | 99.9 % | 2 | 83.9 h | 3.0 min |
| R1 | 99.4 % | 4 | 41.7 h | 14.8 min |
| R2 | 98.6 % | 25 | 6.6 h | 5.5 min |
| R3 | 99.6 % | 3 | 55.8 h | 11.9 min |
| R4 | 98.8 % | 8 | 20.7 h | 15.3 min |

## Data notes

- 1 stoppage(s) had no RESUME line; the end was taken from the next cycle report.
