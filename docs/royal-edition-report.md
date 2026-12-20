# NEURA-X 2.0 · Royal Edition

**Finale ready with documented limitations**  ·  211 passed  ·  0 failed  ·  1 warning

[Open the local app](http://127.0.0.1:8000/) · [Before and after](royal/index.md) · [Launch instructions](../README.md)

| Obsidian and gold | Ivory and gold |
| --- | --- |
| [![Dark overview](royal/dark-overview.png)](royal/dark-overview.png) | [![Light overview](royal/light-overview.png)](royal/light-overview.png) |

The guided demo answered the attendance question, exposed a rounded average of **7** where the exact result was **6.625**, repaired the SQL, opened the holdout results and verified the signed receipt. The run ended in Evaluation Arena. The same path worked in both themes with nonlocal browser requests blocked.

## 1. Model

Codex reported **Astra 6.3** (`gpt-6.3-astra`, reasoning effort `xhigh`) for the active project thread before implementation. No substitute was used. This identifies the development session. The application retains its existing runtime query providers and offline mode.

## 2. What returned

The interface in Git revision `6ecd378` and the [earlier capture](screens/before.png) informed the centered question, prominent microphone, generous spacing, Cinzel wordmark and champagne accents. The [finale release](screens/home.png) supplied the verification workflows and guided demonstration. Both remain reachable from the new shell.

## 3. Design system

[finale.css](../frontend/finale.css) defines the palettes, type scale, navigation, surfaces, focus treatment and viewport rules. Cinzel, Playfair Display and DM Sans are bundled locally with licenses. An original faceted N and [engraved ribbon](../frontend/engraving.svg) use SVG. The [generator](../tools/engraving.cjs) draws the folded lines, orbit and fine particles. Icons come from a local Lucide sprite.

Gold indicates identity, selection and actions. Text labels accompany green, amber, red and neutral gray for passed, uncertain, failed and unavailable or skipped checks. The overview uses the server's recent activity window of up to 100 records and the checked-in evaluation artifact. Empty states allow a first question without inserting fictional conversations.

## 4. Ivory and gold

White work surfaces sit against a warm ivory canvas with darker text, champagne edges and deeper gold controls. The [answer](royal/light-chat.png), [SQL comparison](royal/light-repair.png) and [evidence chain](royal/light-evidence.png) retain independent contrast for data, annotations and verification status.

## 5. Obsidian and gold

Dark surfaces separate the navigation, composer and inspectable results. Gold gradients emphasize the [opening screen](royal/dark-welcome.png) and selected actions. The [verification timeline](royal/dark-trust.png) keeps code and status legible against neutral backgrounds. Theme selection persists locally and applies before the main interface renders.

## 6. Navigation and verification workspaces

The desktop sidebar expands to 270–292 px and collapses to a remembered 74 px rail. Icon controls have accessible names and hover or focus labels. At 900 px and below, the menu becomes a modal drawer with Escape dismissal. Settings, theme and live service status remain available.

| Workspace | What can be inspected |
| --- | --- |
| Trust Intelligence | Ten expandable checks with recorded outcomes, details and timing where available. Audit an answer and Hallucination Lab remain accessible. |
| Counterfactual Lab | Choose a synthetic world and compare expected and observed results. Inspect the supplied witness rows, up to 12 when available. A pass count does not imply hidden evidence. |
| AutoHeal Studio | Compare original and revised SQL, review individual attempts and select a holdout result. The precision example exposes why rounding changed the answer. |
| Evidence DNA | Inspect the fingerprint, root, twelve connected stages, claim references and receipt. Check signatures and a pinned key independently. A changed server identity is flagged on saved evidence. A valid signature establishes provenance, not semantic accuracy. |
| Evaluation Arena | Review the saved results by category, pipeline comparison and confusion matrices. |
| Database Explorer and Audit History | Find databases, tables or columns, expand sample previews, upload data, and search or filter server activity. |

The only production Python edit is in [launch.py](../backend/launch.py). A repeat launch can reuse a healthy local instance after checking the served index and evidence key endpoint, including a matching configured key when present. The query service, SQL safety checks, verification engines, API contracts and source database records were left intact.

## 7. Conversations

New conversations use the first question as the initial title. Recent and pinned lists support reopening, search by title, content or SQL, rename, pin, unpin and confirmed deletion of one or all saved threads. Users can restore a prior answer, refine its question, inspect SQL, copy results, open charts, export CSV or JSON, and read answers aloud.

Enter sends and Shift+Enter inserts a line. **Stop waiting** cancels the browser request. Server work may still finish. A supported rank change such as “top 2 instead” previews the complete question using a completed ranking contract in the same conversation and database. Other follow-ups can use **Refine question**. Switching databases starts a separate conversation.

## 8. Persistence and privacy

[conversations.js](../frontend/conversations.js) stores threads in IndexedDB under `neurax.royal`. A thread includes its database identifier, timestamps, questions, actual answers, SQL, checks, repair information and complete evidence receipts. Preferences, the active thread identifier and legacy pinned prompts use localStorage. Audio and provider credentials are excluded from the thread store.

**Saving is on by default.** Turn it off before the first question to keep a temporary conversation in memory until reload. Storage failure produces a warning and leaves querying available. Saved results can contain readable, sensitive rows. Use a trusted browser profile. The app adds no storage encryption or synchronization across devices, browser profiles or tabs. Browser origin matters, including the hostname and port. Clearing site data removes the archive.

Server Audit History is separate and volatile. Removing a local thread or choosing temporary mode does not erase server audit entries. Clear that history separately when appropriate.

## 9. NEURA-X Voice

Open Voice, then select **Start recording** to request microphone access. The interface handles starting, interim text, stop, cancel, review, editing and explicit submission. A session has a 45-second limit. The waveform draws measured input amplitude from Web Audio. Cleanup releases input tracks, including late arrivals after cancellation. Typing remains available if access fails.

Spoken answers use local browser voices and include the verification warning when applicable. The controls support voice and speed selection, pause, resume and stop.

## 10. Languages and actual voice coverage

| Capability | Verified scope |
| --- | --- |
| English (India) and English (US) | The UI requests `en-IN` or `en-US`. Live recognition accuracy was not tested. |
| Tamil (India) | `ta-IN` appears only if the browser reports an available local recognition pack. No live Tamil test or translation claim. |
| Microphone | Edge enumerated one input with permission at prompt. The test did not grant recording access. Actual denial and unsupported states were exercised. |
| Transcript | A controlled recognition event tested text review and editing. The edited question went to the real query service. |
| Spoken answers | Edge exposed eight local voices. Play, pause, resume and stop were exercised. Audio quality was not assessed. |

**No language was verified with live speech.** Real microphone capture, waveform behavior with physical input and end-to-end transcription remain untested.

## 11. Voice offline limits

A browser may send speech to its recognition service. On-device operation depends on browser support and available language packs. Offline recognition was not certified. Local playback depends on installed voices. Use typed questions for a guaranteed demonstration path on the tested local setup.


## 12. Motion and accessibility

Short CSS transitions cover the rail, cards, overlays, answer presentation and SQL comparison. Verification details follow the response from the application. The interface does not run a simulated sequence of checks. Keyboard focus, modal dismissal and reduced-motion settings were exercised. A full assistive-technology audit remains outside this test coverage.

## 13. Responsive results

The interaction suite visited Overview, Ask, Trust, Lab, Repair, DNA, Arena, Explorer, History and Settings at each size with reduced motion enabled. The composer stayed inside the visible viewport. No unexpected horizontal overflow appeared in the monitored page, content, dialog or composer containers. Tables and code retain their own horizontal scrolling.

| Edge viewport | Navigation | Result |
| --- | --- | --- |
| [1920 × 1080](royal/overview-1920.png) | Desktop | 10 views passed |
| [1440 × 900](royal/overview-1440.png) | Desktop | 10 views passed |
| [1366 × 768](royal/overview-1366.png) | Laptop | 10 views passed |
| [1024 × 768](royal/overview-1024.png) | Compact desktop | 10 views passed |
| [768 × 1024](royal/overview-768.png) | Drawer | 10 views passed |
| [390 × 844](royal/overview-390.png) | Drawer | 10 views passed |

The separate full light and dark walkthroughs covered 14 views per theme at 1366 × 768. These measurements use browser viewports. No physical phone or tablet was used.

## 14. Browser testing

All three Playwright runs passed in headless Microsoft Edge against a local application server. The test harness used temporary upload storage. There were no unexpected page or console errors in the final runs.

| Command | Coverage |
| --- | --- |
| `node tools/browser.cjs` | Startup, offline attendance answer (Arun, 96), exports, receipt reimport, valid signature, modified receipt, wrong key, oversized receipt handling and independent CLI and browser verification. A 150-row CSV exercised the 100-row cap, pagination, SQL and chart rendering. A deliberate unknown-table request returned 403 and the next valid request succeeded. |
| `node tools/royal.cjs` | Both theme walkthroughs, guided demo, ten trust steps, witness table, SQL repair, holdout selection, twelve evidence stages, live verification, evaluation, schema search, sample preview and inspection dialogs. |
| `node tools/royal.cjs --interactions` | Rail and theme persistence, keyboard editing, saved and temporary conversations, restore, search, rename, pin and unpin, delete, follow-up scope, database switching, blocked storage, drawer dismissal, voice fallback, speech controls and six viewport sizes. |

Visual review led to fixes for a clipped ribbon edge, cramped laptop navigation, repeated witness content, latest-answer scrolling and a broken trust drawer. Restored evidence now warns about a stale server key. Testing also uncovered selector, modal focus and storage timing issues. The final checks wait for the relevant controls and completed storage transactions.

## 15. Offline operation

During the Royal browser runs, only requests to the test server at `127.0.0.1:8149` were allowed. The interface, typography, icons, diagrams, offline query provider, synthetic tests, repair, receipt checks and guided demo worked under that restriction. The tests also checked local asset references. The machine retained its network connection. No cloud-generation or offline speech result is inferred from the browser restriction.

The first launcher check found port 8000 occupied. After the repeat-launch fix, `start_neurax.bat --check` passed against the matching **existing** local instance. That instance was left running. The independent browser harness started and stopped its own server on port 8149. A fresh batch startup on port 8000 was not tested in this session.

## 16. Regression results

| Run | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| Original suite before UI work | 206 | 0 | 13.62 s |
| Original suite after UI work | 206 | 0 | 13.17 s |
| Final suite including five additional checks | **211** | **0** | **12.16 s** |

The final Python run had one Starlette TestClient/httpx deprecation warning. [Five additional checks](../backend/tests/test_royal.py) cover matching instances, stale builds, configured key identity and offline assets. Node syntax validation passed for all eight frontend scripts and six CommonJS tools. The Tailwind build completed with a stale Browserslist data warning.

The [evaluation file](../frontend/evaluation.json) is byte-identical to `842a3e9` (Git blob `3f6e65564799effa741f79afd2599920ad9a3803`). Its earlier run recorded 77 cases, 37 of 38 faulty candidates detected, 31 of 38 repaired to matching sample results, one false positive, two abstentions in binary scoring and 53.074 ms median pipeline time. These figures were preserved. No new benchmark or latency measurement was performed.

## 17. File inventory

| Area | Created | Modified |
| --- | --- | --- |
| Application | `frontend/royal.js`, `chat.js`, `conversations.js`, `voice.js`, `proof.js`, `mark.svg`, `engraving.svg` | `frontend/index.html`, `benchmark.html`, `app.js`, `arena.js`, `finale.js`, `finale.css` |
| Local assets | `frontend/vendor/icons.svg`, four WOFF2 font files and license notices for the font families and Lucide | `frontend/vendor/utilities.css` |
| Launch and tests | `backend/tests/test_royal.py` | `backend/launch.py` |
| Tooling | `tools/contact.cjs`, `engraving.cjs`, `interactions.cjs`, `royal.cjs` | `tools/browser.cjs`, `tools/bundle.cjs`, `package.json`, `package-lock.json` |
| Review materials | `docs/royal-edition-report.md`, `docs/royal/index.md`, 43 PNGs | `README.md`, `.gitignore` |

## 18. Visual record

[Open the full gallery](royal/index.md) for matched screens, voice states, sidebar variations and responsive captures. The original files in [docs/screens](screens/) are preserved. [Contact sheet A](royal/review-a.png) covers the opening, conversation and repair flow. [Contact sheet B](royal/review-b.png) covers evidence, evaluation and supporting views. The sheets assemble browser captures. Repeated test exports under `docs/royal/regression/` stay outside the checkpoint.

## 19. Remaining defects

No release-blocking fault was observed in the tested flows. The two tooling warnings in section 16 remain. The principal demo risk is microphone and speech-service availability on the presentation machine.

## 20. Limits to keep in mind

- The tests cover Edge on Windows. Other engines, real mobile keyboards, screen readers and physical audio devices need separate validation.
- Saved answers can expose source rows to another user of the same browser profile. Use temporary mode and manage server history separately for sensitive data.
- A browser cancellation can leave server work running. Thread context is limited to the supported follow-up behavior in section 7.
- Finite synthetic challenges can find counterexamples but cannot prove SQL equivalence for all possible databases. Sample agreement and signature validity have separate meanings. Retain a trusted public key when verification must survive a change of server identity.

## 21. Local Git recovery

| Reference | Purpose |
| --- | --- |
| `codex/finale-release` at `842a3e9` | Original finale checkpoint, preserved |
| `codex/royal-baseline` at `842a3e9` | Pre-implementation recovery point |
| `codex/royal-edition` | Final tested workspace, report and gallery |

Resolve the release commit with `git rev-parse --short codex/royal-edition`. Review the changes with `git diff --stat codex/royal-baseline codex/royal-edition`. To open the original in a separate directory without replacing the current files, run `git worktree add --detach ../Neura-X-finale-review codex/finale-release` from the repository. The release checkpoint uses a separate index, leaves the active branch and normal index intact and stays local. Nothing was pushed.

## 22. Finale readiness

**FINALE READY WITH DOCUMENTED LIMITATIONS**

Open Overview and select **Grand Finale demo**. Start with the attendance answer, challenge the rounded average, show the witness and repaired SQL, then verify the original attendance receipt. Finish in Evaluation Arena with the recorded comparison. Use the typed path if the presentation browser cannot provide speech recognition. See the [demo script](finale-demo-script.md).

