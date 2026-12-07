# FormToPart Studio status

**December 1 baseline** · App baseline **0.8.29** · Codex drawing skills **Effective Version 7**

This record links the implemented workflows to the [product acceptance criteria](plan.md). The [GitHub release](https://github.com/zjxflyer/formtopart-studio/releases/tag/v0.8.29) provides the Windows app and the separate skills package. The source baseline for this snapshot is [commit `2468938`](https://github.com/zjxflyer/formtopart-studio/commit/2468938049d0f7b74963de5632e788cba6c261cf).

## December 7, 2026 · Studio 1.0

The local release contains the separate 2D and 3D managers, per-view 2D scheduling, operation-scoped 3D retries, and the pre-queue drawing instruction guardrail.

| Check | Result |
| --- | --- |
| Windows package | Version 1.0 built with Python 3.13.1 and Agents SDK 0.26.2. The delivered EXE passed 21 native self-checks and reported version 1.0 on launch. The home endpoint returned HTTP 200 and the isolated profile opened the bundled sample with its source PDF. |
| Source and SDK regressions | 112 tests passed across the snapshot and selected workspace suites. The SDK test runs the actual Runner, session, nested tools, and blocking guardrail with scripted responses. Refused, unrelated, and unavailable input checks created zero drawing jobs. |
| 2D acceptance | Ten views completed in source order. The first used two cycles and the other nine used one each. A restart resumed the pinned check without redrawing, and an exported plan retained the original 600 mm label plus the separate 550 mm reference. |
| 3D acceptance | Ten items ran in order after a manual API request. The API rejected a request while a 2D item remained unfinished. The first 3D item held after two checks and the other nine passed on their first check. A restarted check reused the saved candidate and a repeat retrieval reused the sealed report. |
| UI and workflow baseline | All frontend source files matched the December 1 snapshot byte for byte. Type checking and both frontend builds passed. The bundled skills matched the Effective Version 7 fingerprint. |

The generation and guardrail checks used scripted responses. Live OpenAI generation and interactive WebView2 navigation with a fresh drawing job remain open.

[Executable and checksum](SHA256SUMS.txt) · [Windows verification](BUILD-VERIFICATION.md) · [SDK tests](desktop-app/tests/test_drawing_agents_upgrade.py) · [View queue tests](desktop-app/tests/test_view_queue_upgrade.py)

## Evidence against the product milestones

| Milestone | Evidence on record | Acceptance still to record |
| --- | --- | --- |
| 1. Codex 2D skills | The shipped bundle records 29 isolated workflow tests and five independent export cases. The skill separates creating, checking and summarizing. [Skill evidence](Codex-skills/evidence/validation-summary.json) | One case record tying a source input to the exported drawing, independent checks, a repair, and continuation from saved state. |
| 2. Codex 3D skills | The shipped 3D skill defines coordinated views, stable part IDs, editing and the handling of provisional values. [3D skill](Codex-skills/skills/drawing-3d-workspace/SKILL.md) | A reproducible run on the shared case demonstrating source traceability, a saved edit and handling of conflicting evidence. |
| 3. 2D workflow in the app | The 0.8.29 packaged app opened the showcase source PDF and its reviewed 2D views. Upgrade regression covers preservation of saved revisions and source evidence. [Release record](BUILD-VERIFICATION.md) · [Regression source](desktop-app/tests/test_github_sample_upgrade.py) | Generate and export a scoped 2D drawing in a fresh project, compare it with the checked Codex output, and record the interrupted-run recovery result. |
| 4. 3D workflow in the app | The 0.8.28 release record demonstrates the saved sample 3D scene and Excel export after reopening. Source code contains the reviewed 2D binding and board-list generation. [Release record](BUILD-VERIFICATION.md#0828-source-replacement) · [Architecture](architecture.md) | Generate a fresh 3D proposal from the shared checked views, record edit persistence, and reconcile the new Excel rows to their saved parts. |

## Snapshot verification

On December 1, the two [sample upgrade regression tests](desktop-app/tests/test_github_sample_upgrade.py) passed against the snapshot using existing local Python dependencies and temporary workspace directories. They cover preserving revisions on upgrade and retaining the older illustration when saved drawing evidence refers to one of its regions. The skill bundle fingerprint and the Windows executable and sample PDF checksums matched their recorded values. The documentation links and referenced source locations were checked locally.

## Release checks and next reproducible run

The 0.8.29 release record reports **21 native self-checks and 39 startup, navigation and package checks**. Those checks used an isolated Windows profile. The 0.8.28 source replacement record documents an upgrade scenario and the saved showcase. Keep those results associated with the releases that produced them. [Build verification](BUILD-VERIFICATION.md)

The next acceptance run starts from a new project with one drawing view in scope. Capture the PDF revision, exact scope, 2D export, independent findings and any repair. Use that checked output as input to 3D, then trace one board-list row back to its part IDs and saved materials. Record the versions, outputs, and pass, fail or blocked results against [plan.md](plan.md).
