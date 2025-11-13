import json, time, uuid, random, argparse, requests

EXAMPLES = [
    {"severity":"P1","service":"payments-api","message":"Database timeout executing query SELECT ...","region":"eastus"},
    {"severity":"P2","service":"auth-service","message":"Authentication token validation failed","region":"westus"},
    {"severity":"P3","service":"orders-api","message":"CPU threshold exceeded on node","region":"eastus2"}
]

def main(api_base: str, count: int = 3, delay: float = 0.5):
    for i in range(count):
        payload = random.choice(EXAMPLES).copy()
        payload["correlation_id"] = str(uuid.uuid4())

        # IMPORTANT: Call FastAPI /simulate instead of Service Bus
        r = requests.post(f"{api_base}/simulate", json=payload, timeout=10)
        
        print("SEND:", i+1, "STATUS:", r.status_code)
        print("RESPONSE:", r.json())

        time.sleep(delay)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--api", default="http://127.0.0.1:8000")
    p.add_argument("--count", type=int, default=3)
    p.add_argument("--delay", type=float, default=0.5)
    args = p.parse_args()
    main(args.api, args.count, args.delay)
