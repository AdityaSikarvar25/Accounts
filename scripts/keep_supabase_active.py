import json
import os
import sys
import time
import urllib.error
import urllib.request


TIMEOUT_SECONDS = 20
MAX_ATTEMPTS = 3


def read_required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is not configured")
    return value


def main() -> int:
    try:
        project_url = read_required_env("SUPABASE_URL").rstrip("/")
        api_key = read_required_env("SUPABASE_PUBLISHABLE_KEY")
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    endpoint = f"{project_url}/rest/v1/accounts?select=id&limit=1"
    headers = {
        "apikey": api_key,
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }

    last_error = "no response"
    for attempt in range(1, MAX_ATTEMPTS + 1):
        request = urllib.request.Request(endpoint, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                status = response.status
                body = response.read()

            if status != 200:
                last_error = f"unexpected HTTP status {status}"
                if status in (408, 429) or status >= 500:
                    if attempt < MAX_ATTEMPTS:
                        time.sleep(2 ** (attempt - 1))
                        continue
                break

            try:
                payload = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                print("Supabase keepalive returned invalid JSON.", file=sys.stderr)
                return 1

            if not isinstance(payload, list):
                print("Supabase keepalive returned an unexpected response shape.",
                      file=sys.stderr)
                return 1

            print("Database keepalive succeeded.")
            return 0

        except urllib.error.HTTPError as exc:
            last_error = f"unexpected HTTP status {exc.code}"
            if exc.code in (408, 429) or exc.code >= 500:
                if attempt < MAX_ATTEMPTS:
                    time.sleep(2 ** (attempt - 1))
                    continue
            break
        except urllib.error.URLError:
            last_error = "connection or network failure"
            if attempt < MAX_ATTEMPTS:
                time.sleep(2 ** (attempt - 1))
                continue
            break
        except TimeoutError:
            last_error = "request timed out"
            if attempt < MAX_ATTEMPTS:
                time.sleep(2 ** (attempt - 1))
                continue
            break

    print(f"Database keepalive failed: {last_error}.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
