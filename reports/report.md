# Robot cell triage report: 23 Nov 2026 – 29 Nov 2026

Log lines read: 4,157 · unreadable lines skipped: 10 · stoppages found: 45 · total downtime: 6 h 6 min

## Fix these first

Ranked by production time lost. Downtime of follow-on faults is counted under the fault that caused them.

| # | Fault | Where | Times | Downtime | of which caused on other machines |
|---|---|---|---|---|---|
| 1 | E-GRIP-01 Gripper vacuum below threshold | R2 | 25 | 2 h 12 min | – |
| 2 | E-PWR-01 Supply voltage dip | PLC | 2 | 1 h 47 min | 1 h 40 min |
| 3 | E-JNT-03 Joint 3 over-temperature | R4 | 3 | 1 h 13 min | – |
| 4 | E-COLL-01 Collision detected | R1 | 1 | 25 min | – |
| 5 | E-CONV-01 Conveyor jam | CV1 | 3 | 21 min | – |

**First checks for E-GRIP-01 (Gripper vacuum below threshold):**

- Inspect and replace the suction cup
- Leak-test the vacuum line
- Clean the ejector filter

## One cause, many alarms

- **Wed 25 Nov 22:00:11**: E-PWR-01 Supply voltage dip on PLC was followed within 3.7 s by R4 (E-COMM-02), R1 (E-COMM-02), R3 (E-COMM-02). Treat it as one problem: 55 min of downtime in total.
- **Sat 28 Nov 14:01:03**: E-PWR-01 Supply voltage dip on PLC was followed within 3.1 s by R4 (E-COMM-02), R1 (E-COMM-02), R3 (E-COMM-02). Treat it as one problem: 52 min of downtime in total.

### Which faults spread, learned from this log

Chains above are started by the list in knowledge.py. This table checks that list against the log: how often each fault was followed by a stop on another machine within seconds, compared with chance.

| Fault | Times | Followed by another stop | Lift over chance | Spreads? | In knowledge.py |
|---|---|---|---|---|---|
| E-PWR-01 Supply voltage dip | 2 | 2 | 1223.4x | yes | yes |
| E-COMM-02 Fieldbus timeout | 6 | 0 | 0.0x | no | yes |

## Getting worse

Nothing is clearly getting more frequent.


## Availability, time between failures and time to repair

| Machine | Available | Stops | Mean time between failures | Mean time to repair |
|---|---|---|---|---|
| CV1 | 99.8 % | 3 | 55.8 h | 7.0 min |
| PLC | 99.9 % | 2 | 83.9 h | 3.6 min |
| R1 | 99.4 % | 5 | 33.4 h | 12.9 min |
| R2 | 98.7 % | 27 | 6.1 h | 5.0 min |
| R3 | 99.6 % | 2 | 83.6 h | 18.6 min |
| R4 | 99.0 % | 6 | 27.7 h | 16.7 min |
