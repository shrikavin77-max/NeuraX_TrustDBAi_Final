"""Local desktop entry point. Ctrl+C stops the foreground server."""
from importlib.util import find_spec
from http.client import HTTPConnection, HTTPException
from pathlib import Path
import sys
import threading
import time
import webbrowser
import json
from urllib.request import build_opener, ProxyHandler


def running_workspace(identity, port=8000):
    """Recognize this local build without following redirects or sending credentials."""
    connection = HTTPConnection("127.0.0.1", port, timeout=1.5)

    def read(path, limit):
        connection.request("GET", path)
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError("Unexpected local response")
        return response.read(limit + 1)

    try:
        if json.loads(read("/health", 1024)).get("status") != "healthy":
            return False
        expected = (Path(__file__).resolve().parents[1] / "frontend/index.html").read_bytes()
        if read("/", len(expected)) != expected:
            return False
        active = json.loads(read("/api/query/evidence/key", 4096))
        if not active.get("public_key") or active.get("algorithm") != "Ed25519":
            return False
        return identity["scope"] not in {"configured", "persisted"} or active["public_key"] == identity["public_key"]
    except (OSError, HTTPException, ValueError, AttributeError):
        return False
    finally:
        connection.close()


def main():
    if sys.prefix == sys.base_prefix:
        raise SystemExit("Please use the project virtual environment.")
    for module in ("fastapi","uvicorn","sqlalchemy","sqlglot","cryptography","multipart","httpx","pydantic"):
        if not find_spec(module):
            raise SystemExit("Missing "+module+". Run setup_neurax.bat.")
    import uvicorn
    from app.main import app
    from app.core.evidence_dna import public_info

    identity = public_info()
    check = "--check" in sys.argv
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8000, log_level="warning"))
    url = "http://127.0.0.1:8000"
    if running_workspace(identity):
        print("NEURA-X is already running at", url, flush=True)
        if not check:
            webbrowser.open(url)
        return
    ready = threading.Event()

    def open_when_ready():
        client = build_opener(ProxyHandler({}))
        try:
            for _ in range(150):
                if server.started:
                    with client.open(url+"/health", timeout=4) as response:
                        if json.load(response)["status"] == "healthy":
                            ready.set()
                            print("NEURA-X ready at", url, flush=True)
                            if not check:
                                webbrowser.open(url)
                            return
                time.sleep(.1)
        finally:
            if check or not ready.is_set():
                server.should_exit = True

    threading.Thread(target=open_when_ready,daemon=True).start()
    print("Initializing sample databases. Press Ctrl+C to stop.",flush=True)
    try:
        server.run()
    except KeyboardInterrupt:
        return
    if not ready.is_set():
        raise SystemExit("Local health check failed.")


if __name__ == "__main__":
    main()
