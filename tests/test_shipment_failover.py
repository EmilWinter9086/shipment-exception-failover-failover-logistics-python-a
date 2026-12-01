from src.shipment_failover import ShipmentEvent, classify_exception


def test_missing_pod_requests_new_proof_before_carrier_case() -> None:
    event = ShipmentEvent(
        shipment_id="SHP-1042",
        status="exception",
        occurred_at="2026-10-23T09:00:00Z",
        exception_code="POD_MISSING",
    )

    decision = classify_exception(event)

    assert decision.shipment_id == "SHP-1042"
    assert decision.action == "request_proof_of_delivery"
