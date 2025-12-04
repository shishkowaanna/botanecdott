import os
import sys
import requests


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    base_url = os.environ.get("EXTERNAL_URL")
    secret = os.environ.get("WEBHOOK_SECRET_TOKEN")

    if not token:
        print("ERROR: TELEGRAM_BOT_TOKEN is not set.", file=sys.stderr)
        sys.exit(1)

    if not base_url:
        print("ERROR: EXTERNAL_URL is not set.", file=sys.stderr)
        sys.exit(1)

    if base_url.endswith("/"):
        base_url = base_url[:-1]

    webhook_url = f"{base_url}/webhook"
    api_url = f"https://api.telegram.org/bot{token}/setWebhook"

    payload = {"url": webhook_url}
    headers = {}

    if secret:
        payload["secret_token"] = secret

    print(f"Setting webhook to: {webhook_url}")

    resp = requests.post(api_url, data=payload, headers=headers, timeout=15)
    print("Status code:", resp.status_code)
    try:
        print("Response:", resp.json())
    except Exception:
        print("Raw response:", resp.text)


if __name__ == "__main__":
    main()
