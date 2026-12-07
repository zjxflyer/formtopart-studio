"""Durable per-view 2D scheduling and assembled evidence verification."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from uuid import uuid4

from .api_drawing_workflow import ReviewBindings, ReviewReport, content_hash, validate_review
from .drafting import drawing_hash
from .drawing_cycle_budget import DrawingCycleBudget, DrawingCycleError
from .drawing_models import DrawingView


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.{uuid4().hex}.tmp")
    try:
        temporary.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False), encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def read_json(path, limit=32 * 1024 * 1024):
    if path.stat().st_size > limit:
        raise ValueError("A drawing checkpoint exceeds its size limit.")
    return json.loads(path.read_text(encoding="utf-8"))


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _view_key(view_id):
    return hashlib.sha256(view_id.encode()).hexdigest()[:20]


class ViewQueue:
    @staticmethod
    def directory(group_path):
        return group_path.with_suffix(".views")

    def __init__(self, group_ledger, project_id, documents, views, *, migrate=True):
        self.root = self.directory(group_ledger.path)
        self.ledgers = {
            view.id: DrawingCycleBudget(self.root / f"{_view_key(view.id)}.json",
                                        project_id=project_id, documents=documents, required_views=[view])
            for view in views
        }
        self.legacy_used = group_ledger.snapshot()["cycles_used"]
        if migrate:
            for ledger in self.ledgers.values():
                if not ledger.path.exists():
                    for number in range(self.legacy_used):
                        lease = ledger.reserve("create_2d" if number == 0 else "repair_2d",
                                               {"legacy_group_cycle": number + 1})
                        ledger.note_failure(lease["lease_id"], phase="migration", category="legacy_group_cycle")
                    ledger.pin_scope()

    def for_view(self, view_id):
        return self.ledgers[view_id]

    def summary(self):
        states = [ledger.snapshot() for ledger in self.ledgers.values()]
        pending = any(state["can_start_drawing"] and not state["can_start_3d"] for state in states)
        checking = any((state["latest_cycle"] or {}).get("state") == "candidate_ready" for state in states)
        return {
            "cycles_used": max((state["cycles_used"] for state in states), default=0),
            "cycles_remaining": max((state["cycles_remaining"] for state in states
                                     if not state["can_start_3d"]), default=0),
            "max_cycles": 2, "can_start_drawing": pending,
            "can_resume_check": checking,
            "can_start_3d": bool(states and all(state["can_start_3d"] for state in states)),
        }

    def _record_path(self, view_id):
        return self.root / f"{_view_key(view_id)}.result.json"

    def pin_check(self, view_id, lease, packet):
        ledger = self.for_view(view_id)
        write_json(self.root / f"{_view_key(view_id)}-{lease['number']}.check.json", packet)
        ledger.pin_check_packet(lease["lease_id"], content_hash(packet))

    def pending_check(self, view_id):
        ledger = self.for_view(view_id)
        latest = ledger.snapshot()["latest_cycle"]
        if not latest or latest["state"] not in ("reserved", "candidate_ready"):
            return None
        check_hash = latest["metadata"].get("check_packet_sha256")
        if not check_hash:
            ledger.note_failure(latest["lease_id"], phase="drawing", category="interrupted")
            return None
        packet = read_json(self.root / f"{_view_key(view_id)}-{latest['number']}.check.json", 128 * 1024 * 1024)
        if content_hash(packet) != check_hash or any(file_hash(item["path"]) != item["sha256"]
                                                     for item in packet["artifacts"]):
            raise DrawingCycleError("The retained view or its check packet changed.")
        return latest, packet

    def save(self, view_id, drawing, artifacts, reports, accepted, limitations, reference_plan, run_root, run_id):
        state = self.for_view(view_id).snapshot()
        latest = state["latest_cycle"]
        if not latest or latest["state"] != "reviewed":
            return
        selected_reports = reports[-1:]
        if (not selected_reports
                or selected_reports[0]["bindings"]["candidate_sha256"] != latest["candidate_sha256"]):
            raise DrawingCycleError("The latest view report is not bound to its candidate.")
        if content_hash(selected_reports) != latest["review"]["report_sha256"]:
            raise DrawingCycleError("The completed view does not match its independent report.")
        if content_hash(artifacts) != latest["review"]["artifacts_sha256"]:
            raise DrawingCycleError("The completed view does not match its saved artifacts.")
        plan_file = Path(artifacts[0]["path"]).parent / f'cycle-{latest["number"]}-plan.json'
        from .drawing_workflow import inventory_identity
        inventory_sha = inventory_identity(read_json(run_root / "native-inventory.json", 128 * 1024 * 1024))
        plan = read_json(plan_file)
        record = {
            "drawing": drawing.model_dump(), "artifacts": artifacts, "reports": selected_reports, "plan": plan,
            "inventory_sha256": inventory_sha, "accepted": accepted, "limitations": limitations,
            "reference_plan": reference_plan, "run_id": run_id, "cycle": latest["number"],
        }
        write_json(self._record_path(view_id), record)

    def read(self, view_id):
        path = self._record_path(view_id)
        if not path.is_file():
            return None
        record = read_json(path)
        ledger = self.for_view(view_id)
        state = ledger.snapshot()
        matching = [cycle for cycle in state["cycles"] if cycle["number"] == record["cycle"]
                    and cycle["state"] == "reviewed"]
        if len(matching) != 1:
            raise DrawingCycleError("The saved view has no completed cycle.")
        cycle = matching[0]
        drawing = DrawingView.model_validate(record["drawing"])
        digest = content_hash({"inventory": record["inventory_sha256"], "plan": record["plan"],
                               "drawings": [drawing_hash(drawing)]})
        root = next((parent for parent in self.root.parents if parent.name == ledger.project_id), None)
        for item in record["artifacts"]:
            artifact = Path(item["path"]).resolve(strict=True)
            if ((root and not artifact.is_relative_to(root.resolve() / "workflow-runs"))
                    or artifact.name != item["artifact_id"] or item["view_id"] != view_id
                    or file_hash(artifact) != item["sha256"]):
                raise DrawingCycleError("A saved view artifact changed.")
        if (drawing.id != view_id or cycle["candidate_sha256"] != digest
                or content_hash(record["artifacts"]) != cycle["review"]["artifacts_sha256"]
                or content_hash(record["reports"]) != cycle["review"]["report_sha256"]
                or cycle["metadata"]["run_id"] != record["run_id"]
                or cycle["review"]["accepted"] is not record["accepted"]):
            raise DrawingCycleError("The saved view no longer matches its checked evidence.")
        return drawing, record["artifacts"], record["accepted"], record["limitations"], record["reference_plan"]


def assemble_working_views(root, drawings, per_view, results):
    """Publish exact checked bytes under the existing working-result artifact URLs."""
    published = []
    for view_id, drawing in drawings.items():
        for item in per_view.get(view_id, ()):
            original = Path(item["path"])
            destination = root / original.name
            if not destination.is_file():
                data = original.read_bytes()
                if hashlib.sha256(data).hexdigest() != item["sha256"]:
                    raise DrawingCycleError("A rendered view changed before assembly.")
                temporary = destination.with_name(f"{destination.name}.{uuid4().hex}.tmp")
                try:
                    temporary.write_bytes(data)
                    temporary.replace(destination)
                finally:
                    temporary.unlink(missing_ok=True)
            if file_hash(destination) != item["sha256"]:
                raise DrawingCycleError("The assembled drawing does not match the reviewed artifact.")
            published.append({**item, "path": destination.name})
    visible = [item for item in published if Path(item["path"]).suffix in (".pdf", ".png")]
    if visible:
        write_json(root / "working-result.json", {
            "schema": "formtopart-working-drawings/2", "kind": "2d", "checked": False,
            "cycle": max((row["cycles"] for row in results), default=1),
            "views": [{"view_id": key, "label": view.label} for key, view in drawings.items()],
            "artifacts": visible,
        })
    return published


def correspondence_binding(model, artifacts, project_id, run_id, source_hash, profile):
    return ReviewBindings(
        project_id=project_id, run_id=run_id, source_set_sha256=source_hash,
        candidate_sha256=content_hash([drawing_hash(view) for view in model.drawings]),
        artifacts_sha256=content_hash([{k: v for k, v in item.items() if k != "path"} for item in artifacts]),
        profile_sha256=profile,
    )


def run_pending_view_check(queue, target, pending, call, documents, verify_groups, rules):
    """Recheck a saved view using the candidate, render and review packet pinned before interruption."""
    from .drafting import stamp_review

    lease, packet = pending
    drawing = DrawingView.model_validate(packet["drawing"])
    artifacts = packet["artifacts"]
    bindings = ReviewBindings.model_validate(packet["bindings"])
    if drawing.id != target.id or bindings.candidate_sha256 != lease["candidate_sha256"]:
        raise DrawingCycleError("The retained check belongs to a different view or candidate.")
    report = call(ReviewReport, "check", packet["content"])
    if any(file_hash(item["path"]) != item["sha256"] for item in artifacts):
        raise DrawingCycleError("The retained drawing changed during its independent check.")
    visible = {item["artifact_id"] for item in artifacts if item["path"].endswith((".pdf", ".png"))}
    accepted = validate_review(report, bindings, "2d", [target.id], list(rules), documents,
                               {item["artifact_id"] for item in artifacts}, packet["owners"], packet["parameters"],
                               {target.id: visible}, allow_customer_references=packet["allow_references"],
                               reference_control_ids=packet["reference_ids"],
                               reference_evidence_parameter_ids=packet["reference_evidence"],
                               practical_customer_review=True)
    _, held = verify_groups(report, packet["required_resolutions"], artifacts, documents)
    reviewed = report.views[0]
    own_source = any(ref.document_id == target.document_id and ref.page == target.page
                     and (ref.region is None or (ref.region[0] < target.region[2] and target.region[0] < ref.region[2]
                                                and ref.region[1] < target.region[3] and target.region[1] < ref.region[3]))
                     for ref in reviewed.source_refs)
    accepted = accepted and own_source and not held and not packet["local_failures"] and not drawing.pending
    notes = list(report.limitations)
    if accepted and report.verdict == "PASS_WITH_LIMITS":
        notes.extend(finding.observed for finding in report.findings)
    drawing = stamp_review(drawing, accepted, [] if accepted else ["The resumed view check requires review."])
    reviews = [report.model_dump()]
    queue.for_view(target.id).note_review(lease["lease_id"], candidate_sha256=lease["candidate_sha256"],
                                         artifacts_sha256=content_hash(artifacts), report_sha256=content_hash(reviews),
                                         verdict=report.verdict, accepted=accepted)
    return drawing, artifacts, reviews, accepted, notes, packet["reference_plan"]


def validate_correspondence(report, model, documents, artifacts, bindings):
    from .geometry import _parts

    identities = {view.id: view for view in model.drawings}
    artifacts_by_view = {ident: {item["artifact_id"] for item in artifacts
                                if item["view_id"] == ident and item["path"].endswith((".pdf", ".png"))}
                         for ident in identities}
    accepted = validate_review(report, bindings, "2d", list(identities), ["R09"], documents,
                               {item["artifact_id"] for item in artifacts},
                               {part.id for part in _parts(model.root)}, {p.id for p in model.parameters},
                               artifacts_by_view, practical_customer_review=True)
    return accepted and all(row.status == "PASS" and any(
        ref.document_id == identities[row.view_id].document_id and ref.page == identities[row.view_id].page
        for ref in row.source_refs) for row in report.views) and report.criteria[0].status == "PASS"


def merge_view_reviews(call, model, documents, index, artifacts, extraction, source_crops,
                       project_id, run_id, source_hash, prompt_pins, root):
    from .autonomous_2d import RULES, _image, _text

    bindings = correspondence_binding(model, artifacts, project_id, run_id, source_hash,
                                      content_hash({"rule": RULES["R09"], "prompts": prompt_pins}))
    content = [_text({"bindings": bindings.model_dump(), "extracted_facts": extraction.model_dump(),
                      "requested_view_ids": [view.id for view in model.drawings],
                      "required_rule_ids": ["R09"], "rule_catalog": {"R09": RULES["R09"]},
                      "artifacts": artifacts})]
    for view in index.views:
        content.extend([_text({"original_view_id": view.id, "document_id": view.document_id,
                              "page": view.page, "region": view.region}), _image(source_crops[view.id])])
    for item in artifacts:
        if item["path"].endswith(".png"):
            path = root / item["path"]
            if file_hash(path) != item["sha256"]:
                raise DrawingCycleError("A cross-view check input changed.")
            content.extend([_text({"view_id": item["view_id"], "artifact_id": item["artifact_id"]}),
                            _image(path.read_bytes())])
    report = call(ReviewReport, "correspondence", content)
    if any(file_hash(root / item["path"]) != item["sha256"] for item in artifacts):
        raise DrawingCycleError("A cross-view check input changed during review.")
    return {"accepted": validate_correspondence(report, model, documents, artifacts, bindings),
            "report": report.model_dump()}
