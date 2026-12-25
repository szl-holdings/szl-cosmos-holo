"""Private one-shot Cosmos client. Never import this module in the public Space."""

import base64
import http.client
import io
import json
import os
import sys
import warnings

from PIL import Image


HOST = "inference.a-11-oy.com"
PATH = "/v1/cosmos/generate"
MODEL = "SZLHOLDINGS/cosmos3-nano-vlm-forge-run2"
REVISION = "63ca28e1c5a82a14a0213d650ae723039e435eab"
IMAGE_LIMIT = 640 * 1024
SIDE_LIMIT = 4096
PIXEL_LIMIT = 4_194_304
ANSWER_LIMIT = 4096
INPUT_LIMIT = 1024 * 1024
RESPONSE_LIMIT = 64 * 1024
TIMEOUT = 15


class Refused(Exception):
    """Only fixed, non-sensitive reasons may be reported to the operator."""


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Refused("Duplicate JSON field.")
        result[key] = value
    return result


def _object(raw):
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    if type(value) is not dict:
        raise Refused("Expected a JSON object.")
    return value


def _check_image(encoded):
    if not isinstance(encoded, str) or not 0 < len(encoded) <= 4 * ((IMAGE_LIMIT + 2) // 3):
        raise Refused("Invalid image size.")
    data = base64.b64decode(encoded, validate=True)
    if len(data) > IMAGE_LIMIT or base64.b64encode(data).decode("ascii") != encoded:
        raise Refused("Expected standard raw base64 within 640 KiB.")
    # Verify the container and decode pixels. Do not trust an extension or magic bytes.
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        for check in ("verify", "load"):
            with Image.open(io.BytesIO(data), formats=("PNG", "JPEG")) as image:
                # Pillow reads the header lazily. Check each handle before decoding.
                width, height = image.size
                if (not 1 <= width <= SIDE_LIMIT or not 1 <= height <= SIDE_LIMIT
                        or width * height > PIXEL_LIMIT):
                    raise Refused("Image dimensions exceed the allowed limits.")
                if (image.format not in ("PNG", "JPEG")
                        or getattr(image, "is_animated", False)
                        or getattr(image, "n_frames", 1) != 1
                        or image.get_format_mimetype() == "image/apng"):
                    raise Refused("Expected a single still PNG or JPEG.")
                if check == "verify":
                    image.verify()
                else:
                    image.load()


def request_body(raw):
    if len(raw) > INPUT_LIMIT:
        raise Refused("Request too large.")
    obj = _object(raw)
    if set(obj) != {"image_b64", "prompt", "max_new_tokens"}:
        raise Refused("Unexpected request fields.")
    prompt = obj["prompt"]
    if not isinstance(prompt, str) or "\x00" in prompt:
        raise Refused("Expected a text prompt without NUL characters.")
    if not 1 <= len(prompt.strip()) <= 1024:
        raise Refused("Prompt must contain 1 to 1024 characters after trimming.")
    tokens = obj["max_new_tokens"]
    if type(tokens) is not int or not 1 <= tokens <= 48:
        raise Refused("Token limit must be an integer from 1 to 48.")
    _check_image(obj["image_b64"])
    obj["prompt"] = prompt.strip()
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def read_response(response):
    if response.status != 200:
        # Never follow a redirect, handle a payment challenge or read an error body.
        raise Refused("Gateway refused the request. No retry.")
    media = response.getheader("Content-Type", "").partition(";")[0].strip().lower()
    if media != "application/json":
        raise Refused("Expected JSON.")
    raw = response.read(RESPONSE_LIMIT + 1)
    if len(raw) > RESPONSE_LIMIT:
        raise Refused("Response too large.")
    obj = _object(raw)
    if (set(obj) != {"model", "revision", "answer", "fallback"}
            or obj["model"] != MODEL or obj["revision"] != REVISION
            or not isinstance(obj["answer"], str) or obj["fallback"] is not False):
        raise Refused("Unverified Cosmos response.")
    answer = obj["answer"]
    if len(answer) > ANSWER_LIMIT or "\x00" in answer or not answer.strip():
        raise Refused("Invalid Cosmos answer.")
    answer.encode("utf-8")  # Reject unpaired surrogates.
    return obj


def run_once(stream):
    # Consume before parsing. Even a failed invocation cannot reuse this process value.
    context = os.environ.pop("PAYMENT_CONTEXT", "")
    if not 1 <= len(context) <= 8192 or not all(33 <= ord(c) <= 126 for c in context):
        raise Refused("Missing or invalid one-use authorization.")
    body = request_body(stream.read(INPUT_LIMIT + 1))
    # Direct HTTPS, default certificate verification, no proxy discovery or redirects.
    conn = http.client.HTTPSConnection(HOST, timeout=TIMEOUT)
    try:
        conn.request("POST", PATH, body=body, headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "PAYMENT-CONTEXT": context,
        })
        result = read_response(conn.getresponse())
        if context in result["answer"]:
            raise Refused("Unsafe response.")
        return result
    finally:
        conn.close()


def main():
    if len(sys.argv) != 1:
        print("Supply only the prepared JSON on stdin.", file=sys.stderr)
        return 2
    try:
        result = run_once(sys.stdin.buffer)
        print(json.dumps(result, allow_nan=False))
        return 0
    except Refused as exc:
        print(str(exc), file=sys.stderr)
    except Exception:
        # Decoder, transport and server errors can contain private input or headers.
        print("Invalid input, transport failure or invalid response.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
