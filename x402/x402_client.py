"""x402_client.py -- stdlib HTTP; optional web3/eth-account for paid calls.

Estate x402 client (Kimi Pro manual-work seat, orchestrated by Nemotron plan step 2).
Implements standard x402 'exact' payments using EIP-3009 TransferWithAuthorization:
the client authorizes the exact USDC amount and the gateway/facilitator settles on Base.
Both x402 v1 and v2 headers are supported. A paid completion is returned only after a
valid settlement response supplies a real transaction hash and the receipt is durably
appended. Fail-closed: no response is ever fabricated.
"""
from __future__ import annotations

import base64
import binascii
import json
import os
import re
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from http.client import HTTPException
from pathlib import Path
from typing import Any

GATEWAY_URL = "https://inference.a-11-oy.com"
BASE_CHAIN_ID = 8453
BASE_NETWORKS = {"base", "eip155:8453"}
BASE_USDC = "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"
MAX_RESPONSE_BYTES = 4 * 1024 * 1024


class X402Error(RuntimeError):
    """Base client error."""


class GatewayUnavailable(X402Error):
    """Network failure or unavailable gateway; never fabricate a completion."""


class ProtocolError(X402Error):
    """Malformed or unexpected gateway response."""


class PaymentError(X402Error):
    """Payment could not be safely authorized or settled."""


class ReceiptError(X402Error):
    """A settled call could not be receipted; completion is withheld."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    # Prevents payment headers from being forwarded to another origin.
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _json_object(raw: bytes, description: str) -> dict[str, Any]:
    try:
        value = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeError):
        raise ProtocolError(f"{description} was not valid UTF-8 JSON") from None
    if not isinstance(value, dict):
        raise ProtocolError(f"{description} was not a JSON object")
    return value


def _decode_header(value: str, description: str) -> dict[str, Any]:
    try:
        raw = base64.b64decode(value.encode("ascii"), validate=True)
    except (ValueError, UnicodeError, binascii.Error):
        raise ProtocolError(f"{description} was not valid base64") from None
    return _json_object(raw, description)


def _encode_header(value: dict[str, Any]) -> str:
    raw = json.dumps(value, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return base64.b64encode(raw).decode("ascii")


def _usdc_cap(value: str) -> int:
    try:
        decimal_value = Decimal(value)
        scaled = decimal_value * Decimal(1_000_000)
        if not decimal_value.is_finite() or decimal_value <= 0:
            raise ValueError
        if scaled != scaled.to_integral_value():
            raise ValueError
        return int(scaled)
    except (InvalidOperation, ValueError):
        raise ValueError("max_amount_usdc must be positive with at most 6 decimals") from None


def _atomic_amount(value: Any) -> int:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+", value):
        raise ProtocolError("x402 amount must be an integer string of USDC base units")
    amount = int(value)
    if amount <= 0:
        raise ProtocolError("x402 amount must be positive")
    return amount


def _display_usdc(amount: int) -> str:
    return f"{amount // 1_000_000}.{amount % 1_000_000:06d}"


class X402Client:
    def __init__(
        self,
        base_url: str = GATEWAY_URL,
        receipt_path: str | os.PathLike[str] = "x402_receipts.jsonl",
        max_amount_usdc: str = "1.00",
        timeout: float = 30.0,
    ) -> None:
        if not base_url.lower().startswith("https://"):
            raise ValueError("x402 gateway must use HTTPS")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self.base_url = base_url.rstrip("/")
        self.receipt_path = Path(receipt_path)
        self.max_amount_atomic = _usdc_cap(max_amount_usdc)
        self.timeout = timeout
        self._opener = urllib.request.build_opener(_NoRedirect())

    def post_json(self, path: str, payload: Any) -> dict[str, Any]:
        """POST once, pay if required, retry with proof, and return completion JSON."""
        url = self.base_url + "/" + path.lstrip("/")
        body = json.dumps(
            payload, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Idempotency-Key": secrets.token_hex(16),
            "User-Agent": "szl-x402-client/1.0",
        }

        status, response_headers, response_body = self._send(url, body, headers)
        if status != 402:
            return self._completion(status, response_body)

        document = self._payment_requirements(response_headers, response_body)
        version = document.get("x402Version")
        if type(version) is not int or version not in (1, 2):
            raise ProtocolError("unsupported or missing x402Version")
        requirement, amount = self._select_requirement(document, version)
        proof = self._payment_proof(version, document, requirement, amount)

        retry_headers = dict(headers)
        proof_header = "PAYMENT-SIGNATURE" if version == 2 else "X-PAYMENT"
        retry_headers[proof_header] = _encode_header(proof)
        status, response_headers, response_body = self._send(url, body, retry_headers)

        settlement = response_headers.get("PAYMENT-RESPONSE")
        if settlement is None:
            settlement = response_headers.get("X-PAYMENT-RESPONSE")
        tx_hash = self._settlement_tx(settlement) if settlement is not None else None

        # Receipt even if settlement succeeded but the completion request later failed.
        if tx_hash is not None:
            self._append_receipt(url, amount, tx_hash)

        if not 200 <= status < 300:
            self._raise_status(status)
        if tx_hash is None:
            raise ProtocolError(
                "paid retry lacked a successful x402 settlement response and tx hash"
            )
        return _json_object(response_body, "completion response")

    def _send(
        self, url: str, body: bytes, headers: dict[str, str]
    ) -> tuple[int, Any, bytes]:
        request = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                data = response.read(MAX_RESPONSE_BYTES + 1)
                if len(data) > MAX_RESPONSE_BYTES:
                    raise ProtocolError("gateway response exceeded size limit")
                return response.status, response.headers, data
        except urllib.error.HTTPError as exc:
            try:
                data = exc.read(MAX_RESPONSE_BYTES + 1)
            except (OSError, HTTPException) as read_exc:
                raise GatewayUnavailable("failed reading gateway error response") from read_exc
            finally:
                exc.close()
            if len(data) > MAX_RESPONSE_BYTES:
                raise ProtocolError("gateway response exceeded size limit")
            return exc.code, exc.headers or {}, data
        except (urllib.error.URLError, TimeoutError, OSError, HTTPException) as exc:
            raise GatewayUnavailable("x402 gateway network request failed") from exc

    @staticmethod
    def _payment_requirements(headers: Any, body: bytes) -> dict[str, Any]:
        encoded = headers.get("PAYMENT-REQUIRED")
        if encoded is None:
            encoded = headers.get("X-PAYMENT-REQUIRED")
        if encoded is not None:
            return _decode_header(encoded, "payment requirements header")
        # Standard x402 v1 compatibility: requirements were returned as JSON body.
        return _json_object(body, "402 payment requirements")

    def _select_requirement(
        self, document: dict[str, Any], version: int
    ) -> tuple[dict[str, Any], int]:
        accepts = document.get("accepts")
        if not isinstance(accepts, list):
            raise ProtocolError("402 response has no accepts list")

        for requirement in accepts:
            if not isinstance(requirement, dict):
                continue
            network = requirement.get("network")
            asset = requirement.get("asset")
            if requirement.get("scheme") != "exact":
                continue
            if not isinstance(network, str) or network.lower() not in BASE_NETWORKS:
                continue
            if not isinstance(asset, str) or asset.lower() != BASE_USDC:
                continue

            amount_key = "amount" if version == 2 else "maxAmountRequired"
            amount = _atomic_amount(requirement.get(amount_key))
            if amount > self.max_amount_atomic:
                raise PaymentError("required payment exceeds configured USDC spending cap")
            return requirement, amount

        raise PaymentError("402 response offered no exact native-USDC payment on Base")

    @staticmethod
    def _payment_proof(
        version: int,
        document: dict[str, Any],
        requirement: dict[str, Any],
        amount: int,
    ) -> dict[str, Any]:
        try:
            from web3 import Web3
            from eth_account import Account  # Installed with web3.
        except ImportError:
            raise PaymentError("paid calls require the optional 'web3' package") from None

        private_key = os.environ.get("X402_PRIVATE_KEY")
        if not private_key:
            raise PaymentError("X402_PRIVATE_KEY is not set")
        try:
            account = Account.from_key(private_key)
        except Exception:
            raise PaymentError("X402_PRIVATE_KEY is invalid") from None

        try:
            pay_to = Web3.to_checksum_address(requirement["payTo"])
            asset = Web3.to_checksum_address(requirement["asset"])
        except Exception:
            raise ProtocolError("payment requirements contain an invalid EVM address") from None
        if int(pay_to, 16) == 0:
            raise ProtocolError("payment recipient cannot be the zero address")

        extra = requirement.get("extra")
        if not isinstance(extra, dict):
            raise ProtocolError("EIP-3009 requirements are missing token domain metadata")
        domain_name = extra.get("name")
        domain_version = extra.get("version")
        if not isinstance(domain_name, str) or not domain_name:
            raise ProtocolError("EIP-3009 token domain name is missing")
        if not isinstance(domain_version, str) or not domain_version:
            raise ProtocolError("EIP-3009 token domain version is missing")
        if extra.get("assetTransferMethod", "eip3009") != "eip3009":
            raise PaymentError("only the EIP-3009 exact transfer method is supported")

        try:
            max_timeout = int(requirement.get("maxTimeoutSeconds", 300))
        except (TypeError, ValueError):
            raise ProtocolError("invalid maxTimeoutSeconds") from None
        if not 1 <= max_timeout <= 86400:
            raise ProtocolError("maxTimeoutSeconds is outside the accepted range")

        now = int(time.time())
        authorization = {
            "from": account.address,
            "to": pay_to,
            "value": str(amount),
            "validAfter": str(max(0, now - 60)),
            "validBefore": str(now + min(max_timeout, 300)),
            "nonce": "0x" + secrets.token_hex(32),
        }
        typed_data = {
            "types": {
                "EIP712Domain": [
                    {"name": "name", "type": "string"},
                    {"name": "version", "type": "string"},
                    {"name": "chainId", "type": "uint256"},
                    {"name": "verifyingContract", "type": "address"},
                ],
                "TransferWithAuthorization": [
                    {"name": "from", "type": "address"},
                    {"name": "to", "type": "address"},
                    {"name": "value", "type": "uint256"},
                    {"name": "validAfter", "type": "uint256"},
                    {"name": "validBefore", "type": "uint256"},
                    {"name": "nonce", "type": "bytes32"},
                ],
            },
            "primaryType": "TransferWithAuthorization",
            "domain": {
                "name": domain_name,
                "version": domain_version,
                "chainId": BASE_CHAIN_ID,
                "verifyingContract": asset,
            },
            "message": authorization,
        }
        try:
            signed = Account.sign_typed_data(private_key, full_message=typed_data)
        except Exception:
            raise PaymentError("EIP-3009 signing failed; use a current web3 release") from None

        payment_payload = {
            "signature": "0x" + bytes(signed.signature).hex(),
            "authorization": authorization,
        }
        if version == 1:
            return {
                "x402Version": 1,
                "scheme": "exact",
                "network": requirement["network"],
                "payload": payment_payload,
            }

        resource = document.get("resource")
        if not isinstance(resource, dict):
            raise ProtocolError("x402 v2 requirements are missing resource metadata")
        return {
            "x402Version": 2,
            "resource": resource,
            "accepted": requirement,
            "payload": payment_payload,
        }

    @staticmethod
    def _settlement_tx(encoded: str) -> str:
        settlement = _decode_header(encoded, "settlement response")
        if settlement.get("success") is False:
            raise PaymentError("x402 facilitator reported settlement failure")
        if settlement.get("success") is not True:
            raise ProtocolError("settlement response did not confirm success")
        network = settlement.get("network")
        if network is not None and (
            not isinstance(network, str) or network.lower() not in BASE_NETWORKS
        ):
            raise ProtocolError("settlement response was not for Base")
        tx_hash = settlement.get("transaction")
        if not isinstance(tx_hash, str) or not re.fullmatch(
            r"0x[0-9a-fA-F]{64}", tx_hash
        ):
            raise ProtocolError("settlement response lacked a valid transaction hash")
        return tx_hash

    def _append_receipt(self, url: str, amount: int, tx_hash: str) -> None:
        parts = urllib.parse.urlsplit(url)
        safe_resource = urllib.parse.urlunsplit(
            (parts.scheme, parts.netloc, parts.path, "", "")
        )
        receipt = {
            "paid_at_utc": datetime.now(timezone.utc)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "amount_usdc": _display_usdc(amount),
            "amount_atomic": str(amount),
            "asset": "USDC",
            "network": "base",
            "chain_id": BASE_CHAIN_ID,
            "tx_hash": tx_hash,
            "resource": safe_resource,
        }
        line = (json.dumps(receipt, sort_keys=True, separators=(",", ":")) + "\n").encode()
        try:
            self.receipt_path.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(
                self.receipt_path,
                os.O_APPEND | os.O_CREAT | os.O_WRONLY,
                0o600,
            )
            with os.fdopen(fd, "ab") as output:
                output.write(line)
                output.flush()
                os.fsync(output.fileno())
        except OSError:
            raise ReceiptError("could not durably append the x402 payment receipt") from None

    @staticmethod
    def _raise_status(status: int) -> None:
        if status >= 500 or status in (408, 425, 429):
            raise GatewayUnavailable(f"gateway returned HTTP {status}")
        raise ProtocolError(f"gateway returned unexpected HTTP {status}")

    @classmethod
    def _completion(cls, status: int, body: bytes) -> dict[str, Any]:
        if not 200 <= status < 300:
            cls._raise_status(status)
        return _json_object(body, "completion response")
