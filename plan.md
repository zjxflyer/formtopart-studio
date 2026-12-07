# FormToPart Studio product roadmap

Studio 1.0 builds on the December 1 snapshot and Codex drawing skills Effective Version 7. See [status.md](status.md) for current evidence and open checks.

## 1.0 Agents SDK milestone

The acceptance scenarios are ten source-ordered 2D outputs, ten manually started 3D work items, a passing first cycle, a held second cycle, and process interruption before and after a candidate is pinned. Verify that independent reports match the actual output bytes and that a read-only correspondence check can hold a group even when its individual views pass. Test allowed, unrelated, malicious, and unavailable intake responses using the existing change endpoint. Check the sample and saved revisions in an isolated Windows profile. Record each check and packaging evidence in [status.md](status.md).

## Objective

Turn source-based drawing work into a repeatable workflow, first in Codex and then in the Windows app. The four milestones give each workflow an observable result and a check that a contributor can reproduce. A reviewer should be able to trace a drawing or model part back to its source and see how the workflow handles unresolved dimensions.

Use matching inputs across the skill and app milestones, including a case with missing or conflicting evidence. The [public sample sheets](customer%20design%20drawing-simple.pdf) provide a repeatable baseline. Compare source references, dimensions, geometry and issue decisions across the two paths. These criteria cover design review. Fabrication approval requires a separate check against the job's production requirements.

## 1. Complete the Codex 2D drawing skills

Use `drawing-workflow` to coordinate the work and `elevation-create-and-audit` to create and check the drawing outputs. The two skills should support a fresh project using a PDF, a sheet list and a project folder.

Acceptance criteria

- Map the agreed plans and elevations on the sample sheets. Each delivered view identifies its source sheet and view. An independent checker compares the exported PDF against the source for geometry, visible dimensions, symbols and readability.
- Record missing or conflicting measurements as open issues with source references. Demonstrate one repair and recheck of the corrected export. Keep the creator's changes and the checker's findings separately recorded.
- Resume an interrupted sample run in a fresh chat using the saved project state. Recover the current sheet, the latest reviewed export and the next open issue.

## 2. Complete the Codex 3D modeling skills

Use `drawing-3d-workspace` with coordinated, checked plans and elevations from milestone 1. The result is an editable model with identifiable parts and source references.

Acceptance criteria

- Build one coordinated model per sample case. An independent checker can select and trace sample parts to the checked views and verify their dimensions, placement and orientation. Flag inferred values and unresolved conflicts in the model or its review record.
- Change one supported part dimension and verify that the affected views update together. Reopen the saved project and confirm that part identities, evidence references and edits persist.
- Check the missing or conflicting evidence case. The review record identifies which geometry is provisional and what evidence would resolve it.

## 3. Integrate the 2D workflow into the Windows app

Translate the reviewed skill workflow into app behavior through the UI, the local service and stored project state. Carry forward source mapping, scope selection, drawing checks and issue tracking. Use milestone 1 outputs as the comparison baseline.

Acceptance criteria

- In a fresh Windows profile, create a new project, import the public PDF, select one room or view, and generate an exportable 2D review drawing through the app. Record the app version, input, chosen scope and exported PDF.
- Compare the app export with the checked Codex result on the same scope. Verify the source sheet and view, the agreed critical dimensions and symbols, and the handling of missing or conflicting evidence.
- Demonstrate that an interrupted or failed run has a clear state and can be retried without losing the imported PDF or the last saved reviewed output. Verify that the project and its source references reopen correctly.

## 4. Integrate the 3D workflow into the Windows app

Use checked 2D evidence from milestone 3 and compare the app model with the Codex reference from milestone 2. Carry part identity and source references through editing and export.

Acceptance criteria

- Create an editable 3D model through the app from the checked 2D views. Select a sample part, inspect its dimensions and source references, make a supported edit, and verify that the edited part persists after reopening. Show how the app reports unresolved evidence when it cannot confirm geometry.
- Assign a board material and export an Excel cutting list for the selected cabinet scope. Compare each exported sample row with the corresponding physical model parts for size, quantity and material.
- Run the packaged Windows smoke check in a fresh profile. Record whether the PDF, reviewed 2D output, 3D edits and Excel export can be reproduced. Link the result of each check from [status.md](status.md).

## Evidence and completion

Record the input, output, version, reviewer or verification method, and pass, fail or blocked result for each criterion. Use the [Effective Version 7 validation](Codex-skills/evidence/validation-summary.json) and [Studio 0.8.29 release checks](BUILD-VERIFICATION.md) as baseline evidence. Assess each against the specific criterion it covers before marking a milestone complete. Keep the current progress and checks in [status.md](status.md).

The plan adapts the milestones, observable acceptance criteria and evidence capture described in [OpenAI's guidance on execution plans](https://developers.openai.com/cookbook/articles/codex_exec_plans).
