import os
import time

import requests


BASE_URL = os.getenv(
    "ACCEPTANCE_BASE_URL", "http://127.0.0.1:18082"
).rstrip("/")
TIMEOUT_SECONDS = 90


def wait_for_response(path):
    url = BASE_URL + path
    deadline = time.monotonic() + TIMEOUT_SECONDS
    last_error = None

    while time.monotonic() < deadline:
        try:
            response = requests.get(url, timeout=5)
        except requests.RequestException as error:
            last_error = error
        else:
            if response.status_code < 500:
                return response
            last_error = RuntimeError(
                f"{url} returned HTTP {response.status_code}"
            )

        time.sleep(2)

    raise RuntimeError(
        f"Timed out waiting for {url}: {last_error}"
    ) from last_error


def main():
    page = wait_for_response("/")
    page.raise_for_status()
    if "<html" not in page.text.lower():
        raise AssertionError("Dashboard response did not contain an HTML page.")
    print("PASS: Dashboard index page is served.")

    health = wait_for_response("/healthz")
    health.raise_for_status()
    if health.text.strip() != "ok":
        raise AssertionError("Dashboard health check did not return 'ok'.")
    print("PASS: Dashboard health endpoint is healthy.")

    api_root = wait_for_response("/api/")
    api_root.raise_for_status()
    if api_root.json().get("status") != "ok":
        raise AssertionError("Dashboard API proxy did not reach the API.")
    print("PASS: Dashboard API proxy reaches the Control API.")

    telemetry = wait_for_response("/api/telemetry/")
    telemetry.raise_for_status()
    if not isinstance(telemetry.json(), list):
        raise AssertionError("Telemetry endpoint did not return a JSON list.")
    print("PASS: API reads telemetry through PostgreSQL.")


if __name__ == "__main__":
    main()
