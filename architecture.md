# FormToPart Studio architecture

FormToPart Studio carries source evidence through four kinds of work: importing a customer PDF, reviewing 2D views, editing a 3D design, and exporting a board list. The UI handles interactions and review. The local service owns generation jobs, domain checks, saved revisions and exports. This division lets the app validate a drawing or model change at the service boundary before it becomes part of the saved project.

## Runtime and workflow boundaries

```mermaid
flowchart LR
    PDF[Customer PDF] --> S2[Source-linked 2D review]
    S2 --> M3[Editable 3D design]
    M3 --> X[Scoped Excel board list]
    UI[Windows WebView2 and React UI] --> API[Local FastAPI service]
    API --> DB[Local project files and SQLite revisions]
    API --> AI[OpenAI Responses API for AI actions]
```

The C# [WebView2 host](desktop-app/desktop-host/StudioWindow.cs) displays the [React workspace](frontend/src/studio/StudioApp.tsx). The [launcher](desktop-app/run_studio.py) binds the FastAPI service to `127.0.0.1`. The [repository layer](desktop-app/studio/repository.py) stores project state and revisions in per-project SQLite files alongside source assets. Import, preview and review of saved work use local data. For AI generation, the [gateway](desktop-app/studio/ai.py) sends task-specific inputs to the OpenAI Responses API and parses structured results. The [credential module](desktop-app/credentials.py) uses Windows DPAPI to protect saved keys.

## Trace a project through the code

| Stage | Code to read | What a reviewer can verify |
| --- | --- | --- |
| Import the PDF | [`upload_document`](desktop-app/studio/server.py#L782) and [`import_document`](desktop-app/studio/documents.py#L82) | The original document and its page previews are available inside the new project. |
| Generate and review 2D | [`run_grouped_2d`](desktop-app/studio/grouped_2d.py#L324), [drawing quality checks](desktop-app/studio/drawing_quality.py), and [drawing export](desktop-app/studio/server.py#L2114) | A group records its source views. The exported view can be compared with the original for dimensions, geometry and symbols. The job UI distinguishes interruption, results ready for review, and results needing review. |
| Build and edit 3D | [`bind_source_2d`](desktop-app/studio/generate_3d.py#L246), [geometry resolution](desktop-app/studio/geometry.py), and [3D save and review](desktop-app/studio/server.py#L1849) | The saved source binding records source PDF hashes and per-view drawing and review hashes. Check an editable part against its evidence and inspect how a change affects the saved revision. |
| Export a board list | [`build_bom`](desktop-app/studio/bom.py#L73) and [Excel rendering](desktop-app/studio/bom.py#L210) | Select an assembly. Report rows carry part IDs, finished and cut dimensions, material and quantity. Incomplete board inputs can be examined through the review report. |

## Decisions visible in the implementation

| Decision | Reason and tradeoff |
| --- | --- |
| Keep the source PDF and drawing review bound to the 3D input | A 3D proposal can be checked against a specific source and review. When the source or reviewed drawing changes, that binding needs to be revalidated before creating a saved design. |
| Store proposals and saved revisions locally | Reviewers can inspect, apply, or revisit an edit with project context. Revision checks and saved source references add work when changing schemas or migrating older projects. |
| Calculate cutting-list rows from model parts and material specifications | The relationship between a row and its boards can be inspected. Export eligibility depends on resolved dimensions, declared board axes, stock fit and material data. |
| Distribute the Codex workflow alongside the app | The [skills](Codex-skills/README.md) expose domain procedures for source mapping, creation, independent checking and 3D coordination. The app implements corresponding behavior through service jobs and persisted project state. The [plan](plan.md) defines how to check outcomes across both implementations. |

The product supports design review. A job's fabrication use requires separate verification of production dimensions, materials, and unresolved details. See [status.md](status.md) for the claims covered by published evidence and the checks still open.
