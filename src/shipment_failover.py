"""Small logistics workflow: classify a shipment exception after configuration routing."""

from __future__ import annotations

import os
import time
from typing import Any

import httpx
from openai import OpenAI
from pydantic import BaseModel, Field

INFRAI_BASE_URL = "https://api.infrai.cc/v1"


class ProofOfDelivery(BaseModel):
    file_name: str
    sha256: str


class ShipmentEvent(BaseModel):
    shipment_id: str
    status: str
    occurred_at: str
    proof_of_delivery: ProofOfDelivery | None = None
    exception_code: str | None = None
    exception_note: str | None = None


class ExceptionDecision(BaseModel):
    shipment_id: str
    action: str = Field(description="The next operational action.")
    reason: str


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status_code: int) -> None:
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status_code = status_code


def _envelope(response: httpx.Response) -> dict[str, Any]:
    """Decode business results before interpreting HTTP status."""
    envelope = response.json()
    if not envelope.get("ok"):
        error = envelope.get("error") or {"code": "UNKNOWN"}
        raise InfraiError(str(error.get("code", "UNKNOWN")), error, response.status_code)
    if response.status_code >= 400:
        raise InfraiError("HTTP_ERROR", envelope, response.status_code)
    return envelope


def set_chat_routing(exclude: list[str] | None = None) -> dict[str, Any]:
    """Set account routing; the same key and base URL serve this control plane."""
    key = os.environ["INFRAI_API_KEY"]
    payload: dict[str, Any] = {"capability": "chat.completions"}
    if exclude:
        payload["exclude"] = exclude
    headers = {"Authorization": f"Bearer {key}"}
    for attempt in range(3):
        response = httpx.request("PUT", f"{INFRAI_BASE_URL}/account/routing/set", json=payload, headers=headers)
        if response.status_code == 429 and attempt < 2:
            retry_after = response.headers.get("Retry-After")
            time.sleep(float(retry_after) if retry_after else 2**attempt)
            continue
        return _envelope(response)
    raise RuntimeError("routing retry budget exhausted")


def classify_exception(event: ShipmentEvent) -> ExceptionDecision:
    """Make the operational choice locally and deterministically."""
    if event.exception_code == "POD_MISSING":
        return ExceptionDecision(
            shipment_id=event.shipment_id,
            action="request_proof_of_delivery",
            reason="The delivery event has no proof-of-delivery file.",
        )
    return ExceptionDecision(
        shipment_id=event.shipment_id,
        action="open_carrier_case",
        reason=event.exception_note or "Carrier review is required.",
    )


def explain_exception(event: ShipmentEvent) -> str:
    """Call chat through the OpenAI-compatible interface after routing is configured."""
    client = OpenAI(base_url="https://api.infrai.cc/v1", api_key=os.environ["INFRAI_API_KEY"])
    response = client.chat.completions.create(
        model="auto",
        messages=[
            {"role": "system", "content": "Summarize the shipment exception in one sentence."},
            {"role": "user", "content": event.model_dump_json()},
        ],
    )
    return response.choices[0].message.content or ""


if __name__ == "__main__":
    shipment = ShipmentEvent(
        shipment_id="SHP-1042",
        status="exception",
        occurred_at="2026-10-23T09:00:00Z",
        exception_code="POD_MISSING",
    )
    print(classify_exception(shipment).model_dump_json())
    if os.environ.get("INFRAI_API_KEY"):
        print(explain_exception(shipment))
