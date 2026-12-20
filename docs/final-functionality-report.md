# Finale readiness

**Ready for the tested typed demonstration after a backend restart.** Development used GPT-6 Codex under the existing approval. The earlier Royal release is preserved at 1078c1e. The new local checkpoint is codex/finale-accuracy. Nothing was published.

## Functional results

- The approved themes and shell remain. The sidebar shows searchable pinned and recent threads inline with three-dot actions. IndexedDB records remain in place. Deleting a conversation leaves the server audit log intact.
- Hallucination Lab now appears in Overview and directly after Trust Intelligence. The header and scenario database track one another. Changing inputs hides stale verdicts. The settings shortcut was removed. All six incorrect examples were flagged and all six reference answers accepted. The ranked CGPA example previously failed because its list length was read as a student measurement. The fix checks the count and row order before separating individual claims.
- Edge smoke runs passed with nonlocal page requests blocked. Both themes covered the guided attendance, counterexample, repair, holdout, receipt verification and evaluation flow. Hallucination Lab was exercised separately in the same runs. Two fresh server launches repeated the walkthrough. The existing port 8000 process was not forcibly stopped. Restart an older server before judging so it loads the new Python code.
- The interaction suite covered six viewport sizes from 390 to 1920 pixels, keyboard entry, drawer, rail, themes, conversation restore, pinning, rename, deletion, search, temporary chats, blocked storage and follow-up isolation. History, settings, schema preview, CSV upload, charts, exports and expected 403 recovery passed. No unexpected console errors were observed. This was not an exhaustive click test of every control.
- Browser tests used temporary upload storage. The real six databases were checked separately through the local API. The last mixed-case table fix was verified with the actual CSV and Python tests. Browser restoration was tested on reload, not across process restarts with an identical browser profile.
- Permission denial, unavailable recognition, editable transcript events, query submission and local speech controls passed. Eight local voices were reported. Live microphone capture, recognition accuracy, physical cancellation, offline speech and playback quality remain untested. Use typed input.
- Python baseline 211 passed. Final 214 passed with one TestClient deprecation warning. JavaScript syntax checks passed. The three added tests cover attendance arithmetic, schema-based aggregates and ranked numeric attribution.

## Data and evaluation

[Database audit](final-database-audit.md) · [Jury script](jury-demo-questions.md) · [Benchmark](benchmark.md)

The offline engine now resolves simple whole-table counts and explicit numeric aggregates from the schema without adding rounding. Intent parsing handles table names with mixed case and disambiguates order items. All 37 independent checks returned matching values and VERIFIED. The upload stayed unchanged. Only three synthetic attendance counts changed.

The first comparison with the prior release flagged changed generation results. A repeat run reproduced the new non-timing results. The 77 cases retained 37/38 detections, 31/38 sample-matching repairs, one false positive and two abstentions. Strict average generation improved from 1/5 to 5/5 on this small set. The measured full median changed from 53.074 to 75.793 ms under concurrent local work. This is not a controlled performance comparison. The separate ten scalar probes still triggered review for every answer and zero explicit contradiction verdicts. Do not describe those probes as successful contradiction detection. The dashboard uses the regenerated file. Historical reports and screenshots remain available at the prior checkpoint.

