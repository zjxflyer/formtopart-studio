# FormToPart Studio status

**December 1, 2026** · App baseline **0.8.29** · Codex drawing skills **Effective Version 7**

This record links the implemented workflows to the [product acceptance criteria](plan.md). The [GitHub release](https://github.com/zjxflyer/formtopart-studio/releases/tag/v0.8.29) provides the Windows app and the separate skills package. The source baseline for this snapshot is [commit `2468938`](https://github.com/zjxflyer/formtopart-studio/commit/2468938049d0f7b74963de5632e788cba6c261cf).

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
