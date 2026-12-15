"""Drive a local NVIDIA Auto Ontology through its API: `python -m track_b.auto_ontology <command>`.

  compile   sign in, turn on semantic compilation, wait until it finishes
  export    save the compiled model as Ossie YAML (data/track_b/ontology.ossie.yaml)
  ask       ask each answer-key question N times (default 3) in its chat;
            every answer, its SQL and its time go to data/track_b/answers.jsonl

Reads APP_URL and the admin login from Auto Ontology's .env (env
AUTO_ONTOLOGY_ENV, default ../../auto-ontology/.env next to this repo), so no
secret lives in this repo.
"""

from __future__ import annotations

import io
import json
import os
import zipfile
import statistics
import sys
import time
from pathlib import Path

import requests

from generator import config as cfg

from . import ROOT

OUT_DIR = cfg.DATA_DIR / "track_b"
DATABASE = "golden_record"


def ao_env() -> dict[str, str]:
    path = Path(os.environ.get("AUTO_ONTOLOGY_ENV", ROOT.parent.parent / "auto-ontology" / ".env"))
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def session() -> tuple[requests.Session, str]:
    env = ao_env()
    url = env.get("APP_URL", "http://localhost:3000").rstrip("/")
    s = requests.Session()
    s.headers["Origin"] = url
    r = s.post(f"{url}/api/auth/sign-in/email", timeout=60,
               json={"email": env["AUTO_ONTOLOGY_ADMIN_EMAIL"], "password": env["AUTO_ONTOLOGY_ADMIN_PASSWORD"]})
    r.raise_for_status()
    return s, url


def compile_model(wait_minutes: int = 90) -> int:
    s, url = session()
    s.put(f"{url}/api/configurations/semantic-compilation", json={"enabled": True}, timeout=60).raise_for_status()
    started = time.perf_counter()
    last = None
    while time.perf_counter() - started < wait_minutes * 60:
        status = s.get(f"{url}/api/semantic-compilation/status", timeout=60).json()
        if status != last:
            print(f"{time.perf_counter() - started:7.0f}s  {status}", flush=True)
            last = status
        if status["calculated"] and not status["running"]:
            print(f"Compiled in about {(time.perf_counter() - started) / 60:.1f} min")
            return 0
        time.sleep(20)
    print("Still compiling; rerun to keep waiting", file=sys.stderr)
    return 1


def export_model() -> int:
    s, url = session()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # An empty list exports every catalog database; golden_record is the only one.
    for fmt, ontology in (("ossie", True), ("auto_ontology", False)):
        r = s.post(f"{url}/api/model/export", timeout=300,
                   json={"databases": [], "format": fmt, "include_ontology": ontology})
        r.raise_for_status()
        if "zip" in r.headers.get("content-type", ""):
            folder = OUT_DIR / f"export_{fmt}"
            folder.mkdir(exist_ok=True)
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                for member in z.namelist():
                    target = (folder / Path(member).name)
                    target.write_bytes(z.read(member))
                    print(f"{fmt}: {target.relative_to(cfg.ROOT).as_posix()} ({target.stat().st_size:,} bytes)")
        else:
            target = OUT_DIR / f"export_{fmt}.yaml"
            target.write_bytes(r.content)
            print(f"{fmt}: {target.relative_to(cfg.ROOT).as_posix()} ({len(r.content):,} bytes)")
    return 0


def ask_once(s: requests.Session, url: str, question: str) -> dict:
    started = time.perf_counter()
    out = {"answer": None, "sql": None, "rows": None, "error": None, "sql_attempts": 0}
    with s.post(f"{url}/api/chat/completions", json={"question": question, "target_db": DATABASE},
                stream=True, timeout=900) as r:
        r.raise_for_status()
        for line in r.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data:"):
                continue
            payload = line.removeprefix("data:").strip()
            if payload == "[DONE]":
                break
            event = json.loads(payload)
            if event.get("type") == "sql":
                out["sql_attempts"] += 1
            elif event.get("type") == "result":
                a = event.get("answer") or {}
                out.update(answer=a.get("response"), sql=a.get("sql_code"), rows=a.get("sql_response_from_db"))
            elif event.get("type") == "error":
                out["error"] = event.get("message")
    out["seconds"] = round(time.perf_counter() - started, 1)
    return out


def ask(repeats: int = 3) -> int:
    questions = json.loads((cfg.TRUTH_DIR / "answer_key" / "questions.json").read_text(encoding="utf-8"))
    s, url = session()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / "answers.jsonl"
    done = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            done.add((row["id"], row["run"]))
    with path.open("a", encoding="utf-8") as f:
        for run in range(1, repeats + 1):
            for q in questions:
                if (q["id"], run) in done:
                    continue
                try:
                    result = ask_once(s, url, q["question"])
                except requests.RequestException as e:
                    result = {"answer": None, "sql": None, "rows": None, "error": str(e), "seconds": None}
                row = {"id": q["id"], "run": run, "question": q["question"], **result}
                f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
                f.flush()
                print(f"run {run} {q['id']}: {result['seconds']}s  {(result['answer'] or result['error'] or '')[:90]!r}",
                      flush=True)
    times = [json.loads(l)["seconds"] for l in path.read_text(encoding="utf-8").splitlines()]
    times = [t for t in times if t is not None]
    if times:
        print(f"Median time {statistics.median(times):.1f}s over {len(times)} answers")
    return 0


def main(argv: list[str]) -> int:
    command = (argv or ["help"])[0]
    if command == "compile":
        return compile_model()
    if command == "export":
        return export_model()
    if command == "ask":
        return ask(int(argv[1]) if len(argv) > 1 else 3)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
