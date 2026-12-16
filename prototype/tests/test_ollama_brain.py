import io
import json
import os
import unittest
from unittest.mock import patch

from harness.brains import OllamaBrain


class OllamaBrainTests(unittest.TestCase):
    def setUp(self):
        self.tools = {
            "wms.list_stock": {
                "description": "list stock",
                "inputSchema": {
                    "type": "object",
                    "properties": {"kind": {"type": "string"}},
                    "required": ["kind"],
                },
            }
        }
        os.environ.pop("OLLAMA_MODEL", None)
        os.environ.pop("OLLAMA_URL", None)

    def tearDown(self):
        os.environ.pop("OLLAMA_MODEL", None)
        os.environ.pop("OLLAMA_URL", None)

    def test_tool_call_name_mapping_and_final_json(self):
        responses = [
            {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [{
                        "function": {"name": "wms__list_stock", "arguments": {"kind": "picking"}}
                    }],
                },
                "prompt_eval_count": 12,
                "eval_count": 4,
            },
            {
                "message": {
                    "role": "assistant",
                    "content": '{"summary":"готово","proposals_created":[],"skipped":[],"shortages":[]}',
                },
                "prompt_eval_count": 8,
                "eval_count": 10,
            },
        ]
        requests = []

        def fake_urlopen(req, timeout):
            requests.append(req)
            payload = responses.pop(0)
            return io.BytesIO(json.dumps(payload).encode("utf-8"))

        brain = OllamaBrain(10, self.tools, "2026-12-12T10:00")
        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            action = brain.next_action(None)
            self.assertEqual(action["name"], "wms.list_stock")
            self.assertEqual(action["arguments"], {"kind": "picking"})

            action = brain.next_action({"rows": []})
            self.assertEqual(action["type"], "final")
            self.assertEqual(action["output"]["summary"], "готово")

        self.assertEqual(len(requests), 2)
        first_body = json.loads(requests[0].data.decode("utf-8"))
        self.assertEqual(first_body["model"], "llama3.1")
        self.assertFalse(first_body["stream"])
        self.assertEqual(first_body["tools"][0]["function"]["name"], "wms__list_stock")
        self.assertEqual(requests[0].full_url, "http://localhost:11434/api/chat")
        self.assertEqual(brain.usage, {"input_tokens": 20, "output_tokens": 14})

if __name__ == "__main__":
    unittest.main()
