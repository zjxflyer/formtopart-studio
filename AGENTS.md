# Guidelines for This Repository

## Project summary

FormToPart Studio is a Windows workspace for reviewing customer PDFs, creating 2D review drawings, editing 3D cabinetry and exporting board lists. The repository also ships reusable Codex skills for drawing work. [Architecture](architecture.md) explains the data flow. [Plan](plan.md) defines the product milestones and acceptance criteria. [Status](status.md) records the evidence for those criteria.

## Key entrypoints

- `frontend/src/studio/` contains the React interface. Start with `StudioApp.tsx` for the workspace and `WorkflowBuildActions.tsx` or `WorkflowRunPanel.tsx` for generation and job feedback.
- `desktop-app/run_studio.py` starts the local service and Windows host. `desktop-app/studio/server.py` defines the API. Follow the relevant handler into source import, drawing generation, geometry, project storage or export.
- `Codex-skills/` is the Effective Version 7 distribution. Start with its [README](Codex-skills/README.md), [manifest](Codex-skills/manifest.json) and [validation evidence](Codex-skills/evidence/validation-summary.json).
- `docs/` is the GitHub Pages publishing source. Repository guidance and product engineering documents live at the root.

## Version 1.0 drawing backend

- Follow the normal project routes in the Studio service. The SDK manager delegates to a source-scoped Drawing Agent or Check Agent. Keep durable work ordering, budget reservations, report validation, and publication in Python.
- Use one 2D allowance per output plan or elevation and one 3D allowance per queued model or draft. Resume against the original operation. A pinned candidate may receive its outstanding check without spending a new draw cycle.
- Check actual artifacts independently and require assembled 2D correspondence before marking the group ready. Stage 3 starts through an explicit generation request after the 2D queue finishes.
- Screen **Describe your changes** before persisting a job. Keep protected prompts, project content, and credentials out of SDK trace records. Validate release dependencies with the SDK version in `requirements.txt`.

## Development workflow

1. Identify the affected behavior and trace it from the UI or skill entry point to the code and project state that own it. Use [architecture.md](architecture.md) for the code map.
2. For multi-stage work, define the expected result and observable acceptance checks in [plan.md](plan.md) before editing. Use the same source fixture when comparing the Codex and app workflows.
3. Make the change at the layer that owns the behavior. For a skill revision, prepare a new distribution and verify that the manifest, instructions and fixtures agree.
4. Check the result through its normal user path and record the outcome in [status.md](status.md). Update [architecture.md](architecture.md) when a boundary or technical decision changes.

## Validation workflow

Choose the checks that cover the changed behavior. Run feature checks in a temporary project or isolated Windows profile.

- Run `pnpm --dir frontend run typecheck` from the repository root for frontend changes after installing dependencies with the lockfile.
- Run `./build.ps1` from the repository root for Windows packaging changes. Use the packaged native self-test when checking the release executable. [Build and self-test instructions](README.md#build-on-windows)
- Run `python -B -m unittest discover -s tests -p test_github_sample_upgrade.py -v` from `desktop-app/` with the Python dependencies installed for sample or upgrade changes. These tests use temporary projects with AI calls disabled.
- Run `python -B Codex-skills/package-tools/bundle_tool.py verify --snapshot Codex-skills` from the repository root to check the skill distribution. Compare against the published fingerprint. [Bundle verification instructions](README.md#start-with-the-skills)
- For drawing or model changes, inspect an exported result against its source pages. For export changes, reconcile the rows with the selected saved assembly, dimensions and material assignments.

## Guardrails

- Carry source document, page and view references through drawing, geometry and export changes. Record missing or conflicting values as review issues and retain the original source and saved revisions.
- Keep a generated proposal, a reviewed drawing, and a saved editable revision distinct in both state and UI. When resuming or retrying a job, verify it still refers to the intended project and source revision.
- Keep provisional or incomplete board data visible in the review path. Fabrication approval requires separate checks against the job’s production requirements.
- Keep the published skills distribution intact. Store credentials, local project databases and private source documents outside the commit. Use public or synthetic inputs in shared test evidence.

## Definition of done

- The requested behavior can be demonstrated through its normal entry point and matches its acceptance criteria.
- Relevant checks pass, and the evidence identifies the version, input, output and verification method. Track failed or blocked acceptance checks as open in [status.md](status.md).
- Affected instructions and architecture notes reflect the implemented behavior. Keep release evidence tied to the version that produced it.
