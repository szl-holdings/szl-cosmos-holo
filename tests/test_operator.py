import ast
import base64
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from PIL import Image

import operator_client as client


def picture(fmt="PNG", size=(2, 2), *, animated=False):
    buf = io.BytesIO()
    image = Image.new("RGB", size, "blue")
    if animated:
        image.save(buf, fmt, save_all=True, append_images=[Image.new("RGB", size, "red")])
    else:
        image.save(buf, fmt)
    return base64.b64encode(buf.getvalue()).decode()


REQUEST = {"image_b64": picture(), "prompt": "  describe  ", "max_new_tokens": 24}
RESULT = {"model": "SZLHOLDINGS/cosmos3-nano-vlm-forge-run2",
          "revision": "63ca28e1c5a82a14a0213d650ae723039e435eab",
          "answer": "blue", "fallback": False}


def dump(obj):
    return json.dumps(obj).encode()


class ClientTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"PAYMENT_CONTEXT": "synthetic.once.only"})
        env.start()
        self.addCleanup(env.stop)
        transport = patch("operator_client.http.client.HTTPSConnection")
        self.connection = transport.start()
        self.addCleanup(transport.stop)
        self.conn = self.connection.return_value
        self.response = self.conn.getresponse.return_value
        self.response.status = 200
        self.response.getheader.return_value = "application/json; charset=utf-8"
        self.response.read.return_value = dump(RESULT)

    def test_visualization_module_syntax(self):
        # Evaluate the Python string literal so escaped newlines are exercised.
        tree = ast.parse(Path("app.py").read_text(encoding="utf-8"))
        scene = next(ast.literal_eval(node.value) for node in tree.body
                     if isinstance(node, ast.Assign)
                     and getattr(node.targets[0], "id", "") == "HOLOGRAM_HTML")
        module = scene.split('<script type="module">')[1].split("</script>")[0]
        self.assertIn("THREE.WebGLRenderer", module)
        subprocess.run(["node", "--input-type=module", "--check"],
                       input=module.replace("__MANIFEST__", "{}"), text=True, check=True)

    def test_browser_to_operator(self):
        data = subprocess.check_output([
            "node", "tests/preparation.mjs", picture(), picture("JPEG"),
            picture("PNG", (4097, 1)), picture("JPEG", (1, 4097)),
            picture("PNG", (2048, 2049)), picture(animated=True),
        ])
        self.assertEqual(client.run_once(io.BytesIO(data)), RESULT)
        self.assertNotIn("PAYMENT_CONTEXT", os.environ)
        self.connection.assert_called_once_with("inference.a-11-oy.com", timeout=15)
        self.conn.request.assert_called_once_with(
            "POST", "/v1/cosmos/generate",
            body=json.dumps(dict(REQUEST, prompt="describe"), separators=(",", ":")).encode(),
            headers={"Accept": "application/json", "Content-Type": "application/json",
                     "PAYMENT-CONTEXT": "synthetic.once.only"})
        self.response.read.assert_called_once_with(65537)
        self.conn.close.assert_called_once()
        with self.assertRaises(client.Refused):
            client.run_once(io.BytesIO(data))
        self.conn.request.assert_called_once()

    def test_valid_boundaries(self):
        for fmt, count in (("PNG", 1), ("JPEG", 48)):
            row = dict(REQUEST, image_b64=picture(fmt), prompt="🌌" * 1024, max_new_tokens=count)
            self.assertEqual(json.loads(client.request_body(dump(row))), row)

    def test_still_image_boundaries(self):
        for fmt, size in (("PNG", (4096, 1024)), ("JPEG", (1024, 4096))):
            with self.subTest(fmt=fmt, size=size):
                client._check_image(picture(fmt, size))

    def test_refuse_before_loading_pixels(self):
        for encoded in (picture("PNG", (4097, 1)), picture("JPEG", (1, 4097)),
                        picture("PNG", (2048, 2049)), picture(animated=True)):
            os.environ["PAYMENT_CONTEXT"] = "synthetic.once.only"
            raw = dump(dict(REQUEST, image_b64=encoded))
            with patch("PIL.ImageFile.ImageFile.load", side_effect=AssertionError("decoded")):
                with self.assertRaises(client.Refused):
                    client.run_once(io.BytesIO(raw))
            self.connection.assert_not_called()

    def test_prompt_nul_never_connects(self):
        with self.assertRaises(client.Refused):
            client.run_once(io.BytesIO(dump(dict(REQUEST, prompt="left\x00right"))))
        self.connection.assert_not_called()

    def test_answer_constraints(self):
        for answer in ("", " \t\r\n\u2003", "\x00", "left\x00right",
                       "a" * 4097, "a" * 4096 + " "):
            self.response.read.return_value = dump(dict(RESULT, answer=answer))
            with self.assertRaises(client.Refused):
                client.read_response(self.response)
        for answer in ("x", "🌌" * 4096, "  blue  "):
            self.response.read.return_value = dump(dict(RESULT, answer=answer))
            self.assertEqual(client.read_response(self.response)["answer"], answer)

    def test_bad_input_never_connects(self):
        bad = [{"prompt": p} for p in ("", "  \n", "a" * 1025, None, 9)]
        bad += [{"max_new_tokens": t} for t in (0, 49, True, 1.0, "1", None)]
        bad += [{"image_b64": s} for s in (
            None, "", "%%", "-_8=", "data:image/png;base64," + picture(),
            picture() + "\n", picture("GIF"), picture()[:32],
            base64.b64encode(b"\xff\xd8\xffbad").decode(),
            base64.b64encode(b"x" * (640 * 1024 + 1)).decode(),
        )]
        bad += [{"model": RESULT["model"]}, {"url": "https://example.invalid"},
                {"PAYMENT_CONTEXT": "injected"}]
        cases = [dump(dict(REQUEST, **change)) for change in bad]
        cases += [b"{}", b"[]", b"{", b"x" * (client.INPUT_LIMIT + 1),
                  b'{"prompt":"hidden",' + dump(REQUEST)[1:]]
        for data in cases:
            os.environ["PAYMENT_CONTEXT"] = "synthetic.once.only"
            with self.assertRaises((client.Refused, ValueError, OSError)):
                client.run_once(io.BytesIO(data))
            self.assertNotIn("PAYMENT_CONTEXT", os.environ)
        self.connection.assert_not_called()

    def test_bad_authorization(self):
        for value in ("", " ", "x\r\nbad", "a" * 8193):
            os.environ["PAYMENT_CONTEXT"] = value
            with self.assertRaises(client.Refused):
                client.run_once(io.BytesIO(dump(REQUEST)))
        self.connection.assert_not_called()

    def test_denial_never_retries(self):
        for code in (201, 301, 302, 307, 308, 401, 402, 403, 404, 429, 503):
            self.conn.reset_mock()
            os.environ["PAYMENT_CONTEXT"] = "synthetic.once.only"
            self.response.status = code
            with self.assertRaises(client.Refused):
                client.run_once(io.BytesIO(dump(REQUEST)))
            self.conn.request.assert_called_once()
            self.conn.close.assert_called_once()
            self.response.read.assert_not_called()

    def test_response_contract(self):
        cases = [dump(dict(RESULT, **change)) for change in (
            {"model": "other"}, {"revision": "stale"}, {"fallback": 0},
            {"fallback": True}, {"answer": None}, {"debug": "extra"},
        )]
        cases += [b"{}", b"[]", b"bad", b"x" * 65537,
                  b'{"fallback":true,' + dump(RESULT)[1:]]
        for raw in cases:
            self.response.read.return_value = raw
            with self.assertRaises((client.Refused, ValueError)):
                client.read_response(self.response)
        self.response.getheader.return_value = "text/html"
        self.response.read.return_value = dump(RESULT)
        with self.assertRaises(client.Refused):
            client.read_response(self.response)

    def test_private_data_never_reported_on_failure(self):
        for failure in (TimeoutError("synthetic.once.only describe"), None):
            os.environ["PAYMENT_CONTEXT"] = "synthetic.once.only"
            self.conn.getresponse.side_effect = failure
            self.response.read.return_value = dump(dict(RESULT, answer="synthetic.once.only"))
            with patch.object(sys, "argv", ["operator_client.py"]), \
                    patch.object(sys, "stdin") as stdin, \
                    patch.object(sys, "stdout", io.StringIO()) as out, \
                    patch.object(sys, "stderr", io.StringIO()) as err:
                stdin.buffer = io.BytesIO(dump(REQUEST))
                self.assertEqual(client.main(), 1)
                self.assertEqual(out.getvalue(), "")
                self.assertNotIn("synthetic.once.only", err.getvalue())
                self.assertNotIn("describe", err.getvalue())
