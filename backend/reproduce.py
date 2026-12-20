"""Rebuild and compare every non-timing output."""
from evaluate import ROOT, main, asyncio, json


def decisions():
    data = json.loads((ROOT/"frontend/evaluation.json").read_text(encoding="utf8"))
    for row in data["results"]:
        row.pop("times")
    for row in data["claims"]["results"]:
        row.pop("latency_ms")
    data["claims"].pop("metrics")
    for mode in data["summary"].values():
        for key in ("p95","maximum","median"):
            mode.pop(key)
    data.pop("host")
    return data


if __name__ == "__main__":
    previous = decisions()
    asyncio.run(main())
    if decisions() != previous:
        raise SystemExit("Non-timing evaluation differences. Review generated files.")
    print("Reproduced decisions and outputs.")
