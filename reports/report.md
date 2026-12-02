# Robot cell triage report: 25 Nov 2026 – 01 Dec 2026

Log lines read: 4,164 · unreadable lines skipped: 10 · stoppages found: 46 · total downtime: 6 h 10 min

## Fix these first

Ranked by production time lost. Downtime of follow-on faults is counted under the fault that caused them.

| # | Fault | Where | Times | Downtime | of which caused on other machines |
|---|---|---|---|---|---|
| 1 | E-GRIP-01 Gripper vacuum below threshold | R2 | 25 | 2 h 20 min | – |
| 2 | E-PWR-01 Supply voltage dip | PLC | 2 | 1 h 35 min | 1 h 29 min |
| 3 | E-JNT-03 Joint 3 over-temperature | R4 | 3 | 1 h 16 min | – |
| 4 | E-COLL-01 Collision detected | R1 | 1 | 25 min | – |
| 5 | E-CONV-01 Conveyor jam | CV1 | 3 | 22 min | – |

**First checks for E-GRIP-01 (Gripper vacuum below threshold):**

- Inspect and replace the suction cup
- Leak-test the vacuum line
- Clean the ejector filter

## One cause, many alarms

- **Fri 27 Nov 22:04:45**: E-PWR-01 Supply voltage dip on PLC was followed within 3.7 s by R3 (E-COMM-02), R4 (E-COMM-02), R1 (E-COMM-02). Treat it as one problem: 48 min of downtime in total.
- **Mon 30 Nov 06:01:46**: E-PWR-01 Supply voltage dip on PLC was followed within 3.8 s by R4 (E-COMM-02), R3 (E-COMM-02), R1 (E-COMM-02). Treat it as one problem: 48 min of downtime in total.

### Which faults spread, learned from this log

Chains above are started by the list in knowledge.py. This table checks that list against the log: how often each fault was followed by a stop on another machine within seconds, compared with chance.

| Fault | Times | Followed by another stop | Lift over chance | Spreads? | In knowledge.py |
|---|---|---|---|---|---|
| E-PWR-01 Supply voltage dip | 2 | 2 | 1227.9x | yes | yes |
| E-COMM-02 Fieldbus timeout | 6 | 0 | 0.0x | no | yes |

## Getting worse

Nothing is clearly getting more frequent.


## Availability, time between failures and time to repair

| Machine | Available | Stops | Mean time between failures | Mean time to repair |
|---|---|---|---|---|
| CV1 | 99.8 % | 3 | 55.8 h | 7.2 min |
| PLC | 99.9 % | 2 | 83.9 h | 3.2 min |
| R1 | 99.3 % | 5 | 33.3 h | 13.3 min |
| R2 | 98.6 % | 26 | 6.4 h | 5.5 min |
| R3 | 99.7 % | 4 | 41.8 h | 7.3 min |
| R4 | 99.0 % | 6 | 27.7 h | 17.1 min |
