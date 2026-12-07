"""No paid API calls. The SDK still runs guardrails, sessions and nested tools."""
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from agents import Model, Usage
from agents.items import ModelResponse
from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText

from studio.ai import AIError
from studio.drawing_agents import DrawingManager


class ScriptedModel(Model):
    def __init__(self, decision="drawing_change"):
        self.decision = decision
        self.steps = []

    async def get_response(self, *args, **kwargs):
        tools = kwargs["tools"]
        identity = uuid4().hex
        if tools:
            name = tools[0].name
            self.steps.append(name)
            item = ResponseFunctionToolCall(type="function_call", call_id=identity, name=name,
                                            arguments='{}' if name == "run_drawing_step" else '{"input":"Scoped Studio step"}')
        else:
            self.steps.append("classify" if kwargs["output_schema"] else "intake")
            if self.decision == "unavailable":
                raise ConnectionError("scripted provider unavailable")
            content = ('{"decision":"' + self.decision + '"}') if kwargs["output_schema"] else "OK"
            item = ResponseOutputMessage(type="message", role="assistant", id=identity, status="completed",
                                         content=[ResponseOutputText(type="output_text", text=content, annotations=[])])
        return ModelResponse(output=[item], usage=Usage(), response_id=identity)

    async def stream_response(self, *args, **kwargs):
        raise AssertionError("unexpected scripted streaming request")
        yield


class ScriptedGateway:
    agents_enabled = True
    effort = "high"

    @asynccontextmanager
    async def agent_client(self):
        yield object()


class DrawingAgentsUpgradeTests(unittest.TestCase):
    def test_each_stage_dispatches_both_specialists_and_persists_only_scoped_session(self):
        model = ScriptedModel()
        with TemporaryDirectory() as temporary, patch.object(DrawingManager, "_model", return_value=model):
            root = Path(temporary)
            for stage in ("2D", "3D"):
                manager = DrawingManager(ScriptedGateway(), stage, root, "test-operation")
                for number in range(10):
                    for role in ("drawing", "check"):
                        self.assertEqual(manager.dispatch(role, view=f"view-{number}", cycle=1,
                                                          action=role, operation=lambda: "host result"), "host result")
            self.assertEqual(model.steps, ["drawing_agent", "run_drawing_step", "check_agent", "run_drawing_step"] * 20)
            self.assertTrue((root / "agents-session.sqlite").is_file())
            trace = (root / "agents-trace.jsonl").read_text(encoding="utf-8")
            for name in ("2D Drawing Manager", "3D Drawing Manager", "Drawing Agent", "Check Agent"):
                self.assertIn(name, trace)
            self.assertNotIn("Scoped Studio step", trace)
            self.assertNotIn("host result", trace)

    def test_blocking_guardrail_accepts_one_drawing_request_and_blocks_before_manager(self):
        for decision, error in (("drawing_change", None), ("unrelated", ValueError),
                                ("injection", ValueError), ("unavailable", AIError)):
            with self.subTest(decision=decision), TemporaryDirectory() as temporary:
                model = ScriptedModel(decision)
                manager = DrawingManager(ScriptedGateway(), "2D", Path(temporary), "test-input")
                with patch.object(DrawingManager, "_model", return_value=model):
                    if error:
                        with self.assertRaises(error):
                            asyncio.run(manager.approve("Scripted input"))
                        self.assertEqual(model.steps, ["classify"])
                    else:
                        asyncio.run(manager.approve("Move the elevation label"))
                        self.assertEqual(model.steps, ["classify", "intake"])

    def test_edit_route_creates_no_job_or_drawing_tools_after_guardrail_failure(self):
        from fastapi.testclient import TestClient
        from studio.server import create_app

        for decision, status in (("unrelated", 422), ("injection", 422), ("unavailable", 503)):
            with self.subTest(decision=decision), TemporaryDirectory() as temporary:
                model = ScriptedModel(decision)
                app = create_app(Path(temporary) / "projects", gateway_factory=ScriptedGateway, autonomous_2d=True)
                with TestClient(app) as client, patch.object(DrawingManager, "_model", return_value=model):
                    project = client.post("/api/studio/projects", json={"name": "Guardrail test"}).json()
                    received = client.post(f'/api/studio/projects/{project["id"]}/ai-edit', data={
                        "expected_revision": project["revision"], "instruction": "Scripted input", "target": "2d",
                    })
                    self.assertEqual(received.status_code, status, received.text)
                    self.assertEqual(model.steps, ["classify"])
                    self.assertIsNone(app.state.repository.latest_job(project["id"]))
