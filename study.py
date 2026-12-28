"""Build a prediction exercise and replay a saved decision with Eshkol Workshop."""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
from importlib.metadata import version
from importlib.resources import files
import json
from pathlib import Path
import subprocess
import sys

import eshkol_workshop as sdk
from eshkol_workshop.workshop import read_csv

ROOT = Path(__file__).resolve().parent
PAGE_DIGEST = "a2d388b4d01932d0beb1e9c1e43c6e6c38292afc211cdaa6aef2ee8cd6611a81"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_base(path):
    study = sdk.load(path)
    editions = study["editions"]
    n = len(study["rows"])
    require(len(editions) < 8, "leave room for a student edition")
    require(n >= 2, "the chart needs at least two initial readings")
    require(editions[-1]["start"] == n, "freeze the teaching edition after the last initial reading")
    offers = editions[-1]["offers"]
    require(n + len(offers) <= 60, "leave room for all proposed readings")
    existing = {x for x, _ in study["rows"]}
    require(all(x not in existing for x, _ in offers), "remove previously observed candidate inputs")
    return study


def validate_entry(base, entry):
    """Only a new B equation and its rationale may change in the student edition."""
    sdk.validate(entry)
    require(all(base[k] == entry[k] for k in ("schema", "title", "x_unit", "y_unit", "rows")),
            "study or starting measurements changed")
    ed = entry["editions"]
    require(ed[:-1] == base["editions"], "keep the exact original editions and add one prediction")
    teacher, student = ed[-2:]
    require(all(teacher[k] == student[k] for k in ("a", "limit", "offers", "start")),
            "reference, cost, test inputs, limit or cutoff changed")
    return entry


def make_entry(base, formula, reason):
    ed = base["editions"][-1]
    entry = sdk.amend(base, a=ed["a"], b=formula, limit=ed["limit"],
                      offers=ed["offers"], reason=reason)
    return validate_entry(base, entry)


def answers(base, path):
    values = read_csv(path, (base["x_unit"], base["y_unit"]))
    require([x for x, _ in values] == [x for x, _ in base["editions"][-1]["offers"]],
            "answer coordinates must match every proposed input exactly once, in order")
    return values


def render(base, has_answer_file=False):
    # The SDK exposes a full offline teaching page, not a separate browser module.
    # Check that exact version and extract only its VM, parser and model kernel.
    require(version("eshkol-workshop") == "0.1.1", "install requirements.txt")
    raw = files("eshkol_workshop").joinpath("Workshop.html").read_bytes()
    require(sha256(raw).hexdigest() == PAGE_DIGEST, "unrecognized Workshop browser runtime")
    source = raw.decode("utf-8")
    engine = source[source.index("<script>"):source.index("const library=")]
    engine += source[source.index("const ops="):source.index("let current=null")]
    html = (ROOT / "lesson.html").read_text(encoding="utf-8")
    script = (ROOT / "lesson.js").read_text(encoding="utf-8")
    init = json.dumps({"base": base, "published": has_answer_file}, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).replace("<", r"\u003c")
    require(html.count("@@PAYLOAD@@") == 1 and html.count("@@RUNTIME@@") == 1, "invalid shell")
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8").replace("--", "—")
    html = html.replace("<html lang=", "<!-- " + license_text + "-->\n<html lang=", 1)
    return html.replace("@@RUNTIME@@", engine + "\n" + script + "\n</script>").replace(
        "@@PAYLOAD@@", init)


def build(base, dest, publish_answers=None):
    released = answers(base, publish_answers) if publish_answers else None
    html = render(base, released is not None)
    dest.mkdir(exist_ok=False, parents=True)
    (dest / "index.html").write_text(html, encoding="utf-8", newline="\n")
    if released:
        # Write only the validated pairs, never the rest of the teacher's folder.
        data = "x,y\n" + "".join(f"{x:.6f},{y:.6f}\n" for x, y in released)
        (dest / "readings.csv").write_text(data, encoding="ascii", newline="\n")
    return {"handout": str(dest / "index.html"), "separate_readings": bool(released)}


def score(base, entry, readings, work):
    validate_entry(base, entry)
    require([x for x, _ in readings] == [x for x, _ in base["editions"][-1]["offers"]],
            "wrong measurement grid")
    # Run the submitted equations before and after supplying observations.
    before = sdk.replay(entry, work=work)
    completed = sdk.record(entry, readings)
    after = sdk.replay(completed, work=work)
    for prev, new in zip(before["editions"], after["editions"], strict=True):
        # The experiment selection score can change once an input has been measured.
        require([c[:4] for c in prev["choices"]] == [c[:4] for c in new["choices"]],
                "adding observations changed predictions")
    original, mine = after["editions"][-2:]
    n = len(readings)
    require(original["later"][0] == mine["later"][0] == n, "wrong evaluation cutoff")
    summary = {"schema": "eshkol.study-check/1", "count": n, "unit": base["y_unit"],
               "mae": {"a": original["later"][1], "b": original["later"][2],
                       "submitted": mine["later"][2]},
               "misses": {"a": original["later"][3], "b": original["later"][4],
                          "submitted": mine["later"][4]},
               "rows": [[row[0], row[1], row[2], row[3], alt[3]]
                        for row, alt in zip(original["rows"][-n:], mine["rows"][-n:], strict=True)]}
    return summary, completed

def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, allow_nan=False, indent=2)
        f.write("\n")


def main():
    app = argparse.ArgumentParser(description=__doc__)
    app.add_argument("--study", type=Path, default=ROOT / "studies" / "harbor.json")
    actions = app.add_subparsers(required=True, dest="action")
    make = actions.add_parser("build", help="write the standalone exercise")
    make.add_argument("--out", type=Path, required=True)
    make.add_argument("--publish-answers", type=Path, help="explicitly include a separate public readings.csv")
    freeze = actions.add_parser("predict", help="create a Workshop-compatible prediction JSON")
    freeze.add_argument("--model", required=True, help="A, B, or an arithmetic expression in x")
    freeze.add_argument("--reason", required=True)
    freeze.add_argument("--out", type=Path, required=True)
    check = actions.add_parser("check", help="validate a prediction before releasing readings")
    check.add_argument("entry", type=Path)
    grade = actions.add_parser("score", help="replay the participant's prediction with the readings")
    grade.add_argument("entry", type=Path)
    grade.add_argument("--answers", type=Path, required=True)
    grade.add_argument("--out", type=Path, required=True)
    grade.add_argument("--work", type=Path, required=True)
    args = app.parse_args()
    try:
        base = read_base(args.study)
        if args.action == "build":
            result = build(base, args.out, args.publish_answers)
        elif args.action == "predict":
            ed = base["editions"][-1]
            formula = {"A": ed["a"], "B": ed["b"]}.get(args.model, args.model)
            entry = make_entry(base, formula, args.reason)
            write(args.out, entry)
            result = {"prediction": str(args.out), "checked": "structure only"}
        elif args.action == "check":
            validate_entry(base, sdk.load(args.entry))
            result = {"checked": "structure only", "entry": str(args.entry)}
        else:
            entry = sdk.load(args.entry)
            observed = answers(base, args.answers)
            summary, final = score(base, entry, observed, args.work)
            args.out.mkdir(parents=True, exist_ok=False)
            write(args.out / "scores.json", summary)
            write(args.out / "observed.json", final)
            sdk.publish(final, args.out / "replay.html")
            (args.out / "submitted.esk").write_text(sdk.program(final), encoding="utf-8", newline="\n")
            result = summary
        print(json.dumps(result, allow_nan=False))
        return 0
    except (ValueError, OSError, TypeError, KeyError, RuntimeError, RecursionError,
            subprocess.SubprocessError, OverflowError, csv.Error, AttributeError) as exc:
        print(json.dumps({"status": "invalid", "error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
