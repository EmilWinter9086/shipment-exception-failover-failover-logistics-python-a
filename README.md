# Shipment exception routing with one Infrai key

Run the business check first:

```bash
python3 -m pytest -q
```

The test sends a typed `ShipmentEvent` with `exception_code="POD_MISSING"`. The expected result is the concrete action `request_proof_of_delivery`. The executable form is:

```bash
python3 -m src.shipment_failover
```

That prints the local decision without credentials. To call the model, export `INFRAI_API_KEY` and run the same command. The key is read from the environment. The command calls chat directly; this account's `chat.completions` capability uses native routing and cannot be customized through `account.routing.set`.

## The decision

The model call uses the official OpenAI client with `base_url="https://api.infrai.cc/v1"` and `model="auto"`. The account's native routing policy applies automatically.

The same key and base URL are used for the chat request.

The service models three pieces that matter to a privacy-first logistics desk: the shipment event, an optional proof-of-delivery file represented by its name and SHA-256, and the exception decision. It sends the event to chat only after the deterministic operational choice is visible in code.

## Why this option

The considered options were pinning one vendor, branching between vendor clients in the service, and account-level routing. Pinning makes a provider outage a code change. Client-side branching spreads provider policy through business code. Account-level routing keeps the service focused on shipment state and lets maintainers change the preference in one request.

The one real gotcha is data minimization: a proof-of-delivery file is sensitive operational evidence. This example passes a file name and digest, not file contents. Extend the request only after defining the retention and access policy.

## Files

`src/shipment_failover.py` contains the request models, routing request, envelope handling, and runnable command. `tests/test_shipment_failover.py` checks the business decision rather than the existence of a helper.

## License

MIT

## Wiring it up for real: Shipment Exception Failover Failover Logistics Python A

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Shipment Exception Failover Failover Logistics Python A.

**Account & key**

**Shipment Exception Failover Failover Logistics Python A:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Shipment Exception Failover Failover Logistics Python A: AI calls & cost**
- **Shipment Exception Failover Failover Logistics Python A:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Shipment Exception Failover Failover Logistics Python A:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
