import io
import json
from pathlib import Path
import tempfile
import unittest

from anti_tsv.server import CURRENT, LEGACY, MAX_FRAME, PREFIX, ROLES, StdioPeer, serve


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "journal.sqlite"
        self.peer = StdioPeer(self.db, "liaison")
        self.meta = {PREFIX + "clientCapabilities": {}, PREFIX + "protocolVersion": CURRENT}

    def frames(self, *requests):
        source = io.BytesIO(b"".join(
            r if isinstance(r, bytes) else json.dumps(r).encode("utf-8") + b"\n" for r in requests))
        dest = io.BytesIO()
        serve(self.peer, source, dest)
        return [json.loads(line) for line in dest.getvalue().splitlines()]

    def request(self, method, **params):
        return {"id": 1, "jsonrpc": "2.0", "method": method, "params": params}

    def test_current_client_starts_with_call_and_receives_the_same_text_and_structured_receipt(self):
        arguments = {"requirement": "config-observer-parity-v1", "case_id": "case", "operation_id": "op"}
        call = self.request("tools/call", _meta=self.meta, name="open_change", arguments=arguments)
        [opened, discovered] = self.frames(call, self.request("server/discover", _meta=self.meta))
        result = opened["result"]
        self.assertFalse(result["isError"])
        self.assertEqual(result["resultType"], "complete")
        self.assertEqual(json.loads(result["content"][0]["text"]), result["structuredContent"])
        self.assertEqual(result["structuredContent"]["next_owner"], "developer")
        self.assertEqual(discovered["result"]["supportedVersions"], [CURRENT, *LEGACY])
        self.assertEqual(discovered["result"]["capabilities"], {"tools": {}})

    def test_legacy_handshake_is_per_process_and_each_supported_revision_lists_its_role(self):
        for version in LEGACY:
            self.peer = StdioPeer(self.db, "developer")
            init = self.request("initialize", protocolVersion=version, capabilities={},
                                clientInfo={"name": "test", "version": "1"})
            initialized = {"jsonrpc": "2.0", "method": "notifications/initialized"}
            initial, premature, ready = self.frames(init, self.request("tools/list"), initialized,
                                                     self.request("tools/list"))
            self.assertEqual(initial["result"]["protocolVersion"], version)
            self.assertEqual(premature["error"]["code"], -32602)
            self.assertNotIn("resultType", ready["result"])
            self.assertIn("submit_candidate", [tool["name"] for tool in ready["result"]["tools"]])
        self.peer = StdioPeer(self.db, "developer")
        self.assertIn("error", self.frames(self.request("tools/list"))[0])

    def test_malformed_or_oversized_frame_recovers_at_next_request(self):
        invalid_json, too_big, ok = self.frames(b"\xff\n", b"x" * MAX_FRAME + b"\n",
                                                self.request("tools/list", _meta=self.meta))
        self.assertEqual(invalid_json["error"]["code"], -32700)
        self.assertEqual(too_big["error"]["code"], -32600)
        self.assertIn("tools", ok["result"])

    def test_version_rejection_is_independent_of_other_requests(self):
        bad = {**self.meta, PREFIX + "protocolVersion": "future"}
        wrong, missing, supported = self.frames(
            self.request("tools/list", _meta=bad),
            self.request("tools/list", _meta={PREFIX + "protocolVersion": CURRENT}),
            self.request("tools/list", _meta=self.meta))
        self.assertEqual(wrong["error"]["code"], -32022)
        self.assertIn(CURRENT, wrong["error"]["data"]["supported"])
        self.assertEqual(missing["error"]["code"], -32602)
        self.assertTrue(supported["result"]["tools"])

    def test_discovery_and_dispatch_apply_the_same_role_boundary(self):
        for role in ROLES:
            self.peer = StdioPeer(self.db, role)
            listed, denied = self.frames(
                self.request("tools/list", _meta=self.meta),
                self.request("tools/call", _meta=self.meta,
                             name="read_change" if role.startswith("rehearsal") else "read_trial", arguments={}))
            names = {t["name"] for t in listed["result"]["tools"]}
            self.assertTrue(names)
            self.assertEqual(denied["error"]["code"], -32602)
            if role in ("rehearsal-baseline", "rehearsal-lesson"):
                self.assertEqual(names, {"read_trial", "submit_judgment"})

    def test_notifications_cannot_mutate_but_argument_errors_reach_the_model(self):
        args = {"case_id": "case", "requirement": "config-observer-parity-v1", "operation_id": "op"}
        notification = self.request("tools/call", _meta=self.meta, name="open_change", arguments=args)
        del notification["id"]
        read = self.request("tools/call", _meta=self.meta, name="read_change", arguments={"case_id": "case"})
        invalid = self.request("tools/call", _meta=self.meta, name="open_change", arguments={**args, "owner": True})
        [unknown, bad_args] = self.frames(notification, read, invalid)
        self.assertTrue(unknown["result"]["isError"])
        self.assertTrue(bad_args["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
