# Workspace and evidence lifecycle

The static pages are presentation only; CSS and JavaScript are separate under
`docs/assets/`. `session.js` owns report request cancellation, evidence
identity, downloads, and history restoration; `workspace.css` owns shared
visual tokens and report controls. Lab-specific behavior remains in each
named script; the original computational engines remain unchanged.

Cart and arm: Undo last command reconstructs the episode from the remaining
commands, including simulated missing telemetry. New attempt/reset clears
the report. A cart baseline is retained only for explicit New attempt
comparison; Reset lab clears that baseline. Playback changes the viewed
sample, never the current evidence. Returning via browser history resets
the page instead of restoring an old session.

Learning: configuration changes invalidate the current results and export,
Run comparison creates a new report, Reset experiment restores defaults.
Trajectory playback is visual inspection of a recorded example, not training.

POST /api/session_report accepts lab, validated input parameters, expected_id
and format. It re-executes the same engine, rejects stale IDs, and produces
PDF summary with evidence identifier and paginated detail, CSV captured
and missing operation rows, or JSON full evidence. Missing telemetry is
never synthesized. No session data stored server-side. The homepage report
uses the existing trusted simulated-log source, snapshot ID and separate
PDF/CSV download formats; stale snapshots return 409. Explicitly saved
homepage assessment stays local to that browser.

All reports describe simulation, not physical safety or clinical evidence.
The PDF generation uses standard library / basic PDF syntax; CSV is UTF-8
with BOM. Run `python -m unittest discover -s tests -v`.

Deployment maps docs/assets/* to assets/*, docs/*.html to root lab pages,
showcase/index.html to index.html, showcase/api/report.mjs to api/report.mjs,
showcase/lib/reliability-export.mjs to lib/reliability-export.mjs, api/*.py
and required robotriage/*.py to matching paths. Vercel remains the serving
layer; compute-intensive policy training should run as asynchronous jobs
outside synchronous web requests in a future backend. Runway is not needed
for this web and Python workload.
