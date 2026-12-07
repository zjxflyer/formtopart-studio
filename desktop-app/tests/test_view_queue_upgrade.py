"""Exercise real native PDF rendering with scripted drawing and check responses."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image
from reportlab.pdfgen.canvas import Canvas

from studio.ai import StudioAIGateway
from studio.api_drawing_workflow import EvidenceExtraction, ReviewReport
from studio.autonomous_2d import AutonomousGroupSelection, AutonomousSourceIndex, SourceScopeReview, run_autonomous_2d


class SimulatedCancellation(RuntimeError):
    pass


class ScriptedDrawingGateway:
    _check_index = staticmethod(StudioAIGateway._check_index)

    def __init__(self, count, *, revise_first=False, stop_first=False):
        self.views = [{"id": f"VIEW_{n}", "document_id": "DOC", "page": 1, "label": f"View {n}",
                       "kind": "elevation" if n else "plan", "plan_reference": "VIEW_0" if n else None,
                       "region": [0, 0, 1, 1], "correspondence_notes": "Synthetic source mapping"}
                      for n in range(count)]
        self.source = {"document_id": "DOC", "page": 1, "region": [0, 0, 1, 1], "text": "600 mm cabinet"}
        self.events = []
        self.revise_first = revise_first
        self.stop_first = stop_first

    def _document_inputs(self, documents):
        return [{"type": "input_text", "text": "Synthetic source"}]

    def _request(self, schema, prompt, content, progress=None):
        context = json.loads(content[0]["text"])
        if schema is AutonomousSourceIndex:
            value = {"project_name": "Synthetic cabinet", "views": self.views, "warnings": []}
        elif schema is SourceScopeReview:
            value = {"bindings": context["bindings"], "verdict": "PASS", "warnings": [], "views": [
                {key: view[key] for key in ("document_id", "page", "kind", "label", "plan_reference", "region")} | {
                    "view_id": view["id"], "action": "accept", "subject_region": view["region"],
                    "annotation_regions": [], "context_regions": [], "source_refs": [self.source],
                    "reason": "Compared with the original cabinet crop"} for view in context["candidate_views"]]}
        elif schema is EvidenceExtraction:
            value = {"source_index": context["pinned_source_index"], "warnings": [],
                     "owners": [{"id": "ROOT", "parent_id": None, "name": "Cabinet", "kind": "assembly",
                                "evidence": [self.source]}],
                     "parameters": [{"id": "WIDTH", "label": "Width", "status": "source", "value_mm": 600,
                                    "observed_value_mm": 600, "expression": None, "evidence": [self.source]}],
                     "dimension_bindings": [{"owner_id": "ROOT", "axis": "width", "parameter_id": "WIDTH"}]}
        elif schema is AutonomousGroupSelection:
            view_ids = set(group["view_id"] for group in context["groups"])
            if len(view_ids) != 1:
                raise AssertionError("A drawing cycle must create one view.")
            self.events.append(("draw", tuple(view_ids)))
            value = {"groups": [{"group_id": group["group_id"], "view_id": group["view_id"],
                                 "action": "retain", "category": "physical_boundary",
                                 "reason": "Retained original synthetic source", "owner_id": None, "role": None}
                                for group in context["groups"]]}
        elif schema is ReviewReport:
            requested = tuple(context["requested_view_ids"])
            assembled = context["required_rule_ids"] == ["R09"]
            self.events.append(("assembled" if assembled else "check", requested))
            if self.stop_first:
                raise SimulatedCancellation("Stopped between rendering and independent checking.")
            passed = not self.revise_first
            self.revise_first = False
            value = {"schema_version": "vwc-drawing-review/1", "target": "2d", "bindings": context["bindings"],
                     "verdict": "PASS" if passed else "REVISE", "findings": [], "limitations": [],
                     "views": [{"view_id": view, "status": "PASS" if passed else "FAIL",
                                "source_refs": [self.source], "finding_ids": [], "notes": "Inspected saved output",
                                "artifact_refs": [{"artifact_id": next(a["artifact_id"] for a in context["artifacts"]
                                    if a["view_id"] == view and a["artifact_id"].endswith(".png")), "region": None}]}
                               for view in requested],
                     "criteria": [{"rule_id": rule, "status": "PASS" if passed else "FAIL",
                                   "supporting_finding_ids": [], "notes": "Inspected"} for rule in context["required_rule_ids"]]}
        else:
            raise AssertionError(schema.__name__)
        return schema.model_validate(value), {}


class ViewQueueUpgradeTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        pdf = self.root / "native.pdf"
        canvas = Canvas(str(pdf), pagesize=(300, 220))
        canvas.rect(30, 30, 150, 100)
        canvas.drawString(40, 150, "600 mm CABINET")
        canvas.save()
        self.documents = [{"id": "DOC", "local_path": str(pdf), "page_count": 1,
                           "sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(), "media_type": "application/pdf"}]

    def run_drawings(self, gateway, name):
        def sheet(inventory, groups, output, prefix, control, **kwargs):
            path = output / (prefix + ".png")
            Image.new("RGB", (80, 80), "white").save(path)
            return [path]

        with patch("studio.autonomous_2d._contact_sheets", side_effect=sheet):
            return run_autonomous_2d(gateway, self.documents, self.root / name, project_id="test", run_id=name,
                                     instruction="Review the cabinet.", individual_views=True,
                                     cycle_ledger_path=self.root / "state" / "drawings.json")

    def test_ten_outputs_are_checked_in_order_and_the_accepted_views_are_reused(self):
        gateway = ScriptedDrawingGateway(10, revise_first=True)
        result = self.run_drawings(gateway, "initial")
        ids = [(view["id"],) for view in gateway.views]
        self.assertEqual(gateway.events, [("draw", ids[0]), ("check", ids[0])] +
                         [(kind, view) for view in ids for kind in ("draw", "check")] +
                         [("assembled", tuple(view[0] for view in ids))])
        self.assertTrue(result["accepted"], result["workflow_receipt"]["issues"])
        self.assertEqual([view["cycles"] for view in result["workflow_receipt"]["view_results"]], [2] + [1] * 9)
        retry = ScriptedDrawingGateway(10)
        self.assertTrue(self.run_drawings(retry, "retry")["accepted"])
        self.assertEqual([event[0] for event in retry.events], ["assembled"])

    def test_restart_checks_the_pinned_first_view_without_redrawing(self):
        with self.assertRaises(SimulatedCancellation):
            self.run_drawings(ScriptedDrawingGateway(2, stop_first=True), "interrupted")
        resumed = ScriptedDrawingGateway(2)
        result = self.run_drawings(resumed, "resume")
        self.assertTrue(result["accepted"], result["workflow_receipt"]["issues"])
        self.assertEqual(resumed.events, [
            ("check", ("VIEW_0",)), ("draw", ("VIEW_1",)), ("check", ("VIEW_1",)),
            ("assembled", ("VIEW_0", "VIEW_1")),
        ])
