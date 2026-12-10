# x402 client usage (Kimi Pro artifact 1 example)

```python
# Set X402_PRIVATE_KEY externally; install web3 for paid calls and never print the key.
from x402_client import X402Client
client = X402Client(
    max_amount_usdc="1.00",
    receipt_path="./x402_receipts.jsonl",
)
payload = {"model": "estate-default", "messages": [{"role": "user", "content": "ping"}]}
completion = client.post_json("/v1/chat/completions", payload)
assert isinstance(completion, dict)
# A settled call appends UTC, exact USDC amount, and settlement tx hash to JSONL.
```
