"""Tests for scripts/sdlc-transition.py — transitions schema v1 writer/validator.

INT-20261215-02 · spec v0.2 (approved 2026-12-15) — P4-6 (AC-1..7, AC-22)
plus P4-1 record binding (AC-9) and P4-2 security veto/waiver (AC-11..13).

Hermetic: tmp_path intent dirs, subprocess CLI, no network, no skips.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "sdlc-transition.py"
INTENT = "INT-20261215-99"
SPEC_VERSION = "v0.2"
HEAD = "a" * 40
SCRIPT_SHA = "b" * 64

GATE_SPECS = {
    "G0": ("idea", "intent", ("ceo-tebo", "ceo"), [("product-produck", "product")]),
    "G1": ("intent", "spec", ("ceo-tebo", "ceo"), [("product-produck", "product")]),
    "G2": (
        "spec",
        "plan",
        ("product-produck", "product"),
        [("architect-songsak", "cto"), ("cybersec-sai", "cybersec")],
    ),
    "G3": (
        "plan",
        "build",
        ("engineering-changful", "engineering"),
        [("product-produck", "product"), ("architect-songsak", "cto")],
    ),
    "G4": (
        "build",
        "test",
        ("engineering-changful", "engineering"),
        [("qa", "qa")],
    ),
    "G5": (
        "test",
        "review",
        ("engineering-changful", "engineering"),
        [("qa", "qa")],
    ),
    "G6": (
        "review",
        "deploy",
        ("qa", "qa"),
        [("minimal-change-engineer", "reviewer"), ("cybersec-sai", "cybersec")],
    ),
}

LEGACY_LINES = [
    '{"ts": "2026-12-15T04:05:23Z", "intent": "INT-20261215-01", "from": "idea", "to": "intent", "gate": "G0", "verdict": "pass", "actor": "ceo-tebo", "checker": "product-produck (@product-produck)", "artifacts": ["intent.md (v0.1,"], "approval": "Owner brief 2026-12-15: \'เริ่ม Phase 3 — manual loop 1 ใบ (G0→G8) ต่อเลย\'"}',
    '{"ts": "2026-12-15T04:05:23Z", "intent": "INT-20261215-01", "from": "intent", "to": "spec", "gate": "G1", "verdict": "pass", "actor": "ceo-tebo", "checker": "product-produck (@product-produck) read-back PASS", "artifacts": ["intent.md (v0.2 accepted)", "g0-g1-product-readback-2026-12-15.md", "spec.md (v0.1 draft — G2 pending)"], "approval": null}',
    '{"ts": "2026-12-15T04:09:00Z", "intent": "INT-20261215-01", "from": "spec", "to": "plan", "gate": "G2", "verdict": "pass", "actor": "product-produck (spec author)", "checker": "architect-songsak (CTO feasibility PASS) · cybersec-sai (ผ่าน+ข้อท้วง LOW, no veto) · ceo-tebo (approve)", "artifacts": ["spec.md v0.2 approved (sha256 53702ffc890ffbb870dab2aef4b5c34b1f91a7986be43d059bcaa2bee61e7d97)", "g2-cto-review-2026-12-15.md", "g2-cybersec-review-2026-12-15.md", "g2-ceo-decision-2026-12-15.md"], "approval": "CEO อนุมัติ spec v0.1 — 2026-12-15"}',
    '{"ts": "2026-12-15T04:17:09Z", "intent": "INT-20261215-01", "from": "plan", "to": "build", "gate": "G3", "verdict": "pass", "actor": "engineering-changful (plan author)", "checker": "product-produck (traceability PASS) · architect-songsak (CTO feasibility PASS) · cybersec-sai (ack) · ceo-tebo (approve)", "artifacts": ["plan.md v0.2 approved (sha256 5d67d55937d9d0f51f8937212c156d0d6768195185a0d89605d94d5ed00f5f80)", "g3-product-traceability-review-2026-12-15.md", "g3-cto-feasibility-review-2026-12-15.md", "g3-cybersec-ack-2026-12-15.md", "g3-ceo-decision-2026-12-15.md"], "approval": "CEO อนุมัติ plan v0.1 — 2026-12-15"}',
    '{"ts": "2026-12-15T04:31:32Z", "intent": "INT-20261215-01", "from": "review", "to": "deploy", "gate": "G6", "verdict": "pass", "actor": "qa (evidence · g5-qa-verification)", "checker": "minimal-change-engineer (code review PASS) · cybersec-sai (security review PASS) · ceo-tebo (G6 decision)", "artifacts": ["g5-qa-verification-2026-12-15.md", "g6-code-review-2026-12-15.md", "g6-cybersec-review-2026-12-15.md", "g6-ceo-decision-2026-12-15.md", "PR #229 @ 43c0034 (CI 49462191951 success)"], "approval": "CEO: G6 passed → ขอ human approval (Owner) ที่ G7"}',
    '{"ts": "2026-12-15T04:40:16Z", "intent": "INT-20261215-01", "from": "deploy", "to": "monitor", "gate": "G7", "verdict": "pass", "actor": "ceo-tebo (deploy)", "checker": "owner-dr-solodev (human approval: อนุมัติ 2026-12-15) · CI on main 9f445a1 success (7/7 checks)", "artifacts": ["PR #229 merged → merge commit 9f445a16966a174761257ca668f9011c4ff165d8", "g7-deploy-2026-12-15.md"], "approval": "Owner อนุมัติ 2026-12-15"}',
    '{"ts": "2026-12-15T04:40:16Z", "intent": "INT-20261215-01", "from": "monitor", "to": "closed", "gate": "G8", "verdict": "pass", "actor": "ceo-tebo (monitor report)", "checker": "post-deploy CI on main 9f445a1 success · no incident", "artifacts": ["g8-monitor-2026-12-15.md"], "approval": null}',
    '{"ts": "2026-12-15T04:19:30Z", "intent": "INT-20261215-01", "from": "build", "to": "test", "gate": "G4", "verdict": "pass", "actor": "engineering-changful (build: commits 83fc803 guard → 43c0034 fix)", "checker": "qa (accept to test)", "artifacts": ["logs/g5-red.log (exit 1)", "logs/g5-green.log (exit 0)", "logs/g5-queue-suite.log (22 passed)", "logs/g5-scope-ac5.log", "PR #229"], "approval": "plan v0.2 approved (G3)", "note": "backfilled 2026-12-15 (record was omitted at gate time; gate itself passed per G5/G6 evidence)"}',
    '{"ts": "2026-12-15T04:28:27Z", "intent": "INT-20261215-01", "from": "test", "to": "review", "gate": "G5", "verdict": "pass", "actor": "qa (g5-qa-verification-2026-12-15.md)", "checker": "qa independent — AC-1..AC-7 PASS · CI 49462191951 success", "artifacts": ["g5-qa-verification-2026-12-15.md"], "approval": null, "note": "backfilled 2026-12-15 (record was omitted at gate time; G5 verdict documented in g5-qa-verification)"}',
]


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha_file(path: Path) -> str:
    return _sha_bytes(path.read_bytes())


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _run(args: list[str], *, stdin: str | None = None, env: dict | None = None):
    e = dict(os.environ)
    e.pop("PYTEST_ADDOPTS", None)
    if env:
        e.update(env)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=REPO_ROOT,
        input=stdin,
        capture_output=True,
        text=True,
        env=e,
        timeout=60,
    )


def _make_intent(
    tmp_path: Path, intent: str = INTENT, spec_version: str = SPEC_VERSION
) -> Path:
    d = tmp_path / intent
    d.mkdir(parents=True, exist_ok=True)
    _write(
        d / "spec.md",
        f"# spec\n\n> **Intent:** {intent} · **Spec version:** {spec_version} · **Status:** approved\n",
    )
    _write(d / "logs" / "red.log", "red log\n")
    _write(d / "logs" / "green.log", "green log\n")
    _write(d / "logs" / "g0.log", "g0 evidence\n")
    return d


def _bootstrap_entry(d: Path, gate: str, idx: int, intent: str = INTENT) -> dict:
    frm, to, actor, checkers = GATE_SPECS[gate]
    ts = f"2026-01-01T00:00:{idx:02d}Z"
    return {
        "schema_version": 1,
        "ts": ts,
        "recorded_at": ts,
        "intent": intent,
        "gate": gate,
        "from": frm,
        "to": to,
        "verdict": "pass",
        "actor": {"id": actor[0], "role": actor[1], "record": None},
        "checker": [
            {"id": cid, "role": crole, "record": None} for cid, crole in checkers
        ],
        "security_record": None,
        "artifacts": [
            {"path": "logs/g0.log", "sha256": _sha_file(d / "logs" / "g0.log")}
        ],
        "refs": {
            "pr": None,
            "head": HEAD if gate in ("G3", "G4", "G5", "G6") else None,
            "ci_run": None,
        },
        "approval": None,
        "automation": None,
        "recorded_by": "manual-bootstrap",
        "prior_attempts": [],
        "supersedes": None,
    }


def _with_bootstrap(
    d: Path,
    gates: tuple[str, ...] = ("G0", "G1", "G2", "G3", "G4"),
    intent: str = INTENT,
) -> Path:
    lines = [
        json.dumps(_bootstrap_entry(d, g, i, intent), ensure_ascii=False)
        for i, g in enumerate(gates)
    ]
    return _write(d / "transitions.jsonl", "\n".join(lines) + "\n")


def _base_record(
    *,
    intent: str = INTENT,
    gate: str = "G5",
    verifier: tuple[str, str] = ("qa", "qa"),
    maker: tuple[str, str] = ("engineering-changful", "engineering"),
    verdict: str = "pass",
    head: str = HEAD,
    spec_version: str = SPEC_VERSION,
    extra: dict | None = None,
) -> dict:
    rec = {
        "schema_version": 1,
        "intent": intent,
        "gate": gate,
        "verifier": {"id": verifier[0], "role": verifier[1]},
        "maker": {"id": maker[0], "role": maker[1]},
        "verdict": verdict,
        "head_sha": head,
        "spec_version": spec_version,
        "checked_at": "2026-12-15T04:00:00Z",
        "findings": {"blocking": 0, "non_blocking": 0, "items": []},
        "artifacts": [],
    }
    if extra:
        rec.update(extra)
    return rec


def _add_g5_records(
    d: Path,
    *,
    intent: str = INTENT,
    head: str = HEAD,
    spec_version: str = SPEC_VERSION,
    qa_verdict: str = "pass",
    sec_verdict: str = "pass",
    unresolved: int = 0,
    severity_max: str = "low",
) -> dict:
    qa_rec = _base_record(
        intent=intent,
        gate="G5",
        verifier=("qa", "qa"),
        maker=("engineering-changful", "engineering"),
        verdict=qa_verdict,
        head=head,
        spec_version=spec_version,
    )
    qa_rec["artifacts"] = [
        {"path": "logs/green.log", "sha256": _sha_file(d / "logs" / "green.log")}
    ]
    qa_path = _write(
        d / "records" / "g5-qa-verdict-2026-12-15.json", json.dumps(qa_rec)
    )

    sec_rec = _base_record(
        intent=intent,
        gate="G5",
        verifier=("cybersec-sai", "cybersec"),
        maker=("engineering-changful", "engineering"),
        verdict=sec_verdict,
        head=head,
        spec_version=spec_version,
    )
    sec_rec["severity_max"] = severity_max
    sec_rec["unresolved_high_critical"] = unresolved
    sec_path = _write(
        d / "records" / "g5-cybersec-2026-12-15.json", json.dumps(sec_rec)
    )

    build_note = _write(d / "records" / "g5-build-note.md", "build note\n")
    return {
        "qa": {
            "path": "records/g5-qa-verdict-2026-12-15.json",
            "sha256": _sha_file(qa_path),
        },
        "sec": {
            "path": "records/g5-cybersec-2026-12-15.json",
            "sha256": _sha_file(sec_path),
        },
        "build": {"path": "records/g5-build-note.md", "sha256": _sha_file(build_note)},
    }


def _g5_entry(d: Path, **record_kwargs) -> dict:
    recs = _add_g5_records(d, **record_kwargs)
    return {
        "schema_version": 1,
        "ts": "2026-01-02T00:00:00Z",
        "intent": INTENT,
        "gate": "G5",
        "from": "test",
        "to": "review",
        "verdict": "pass",
        "actor": {
            "id": "engineering-changful",
            "role": "engineering",
            "record": recs["build"],
        },
        "checker": [{"id": "qa", "role": "qa", "record": recs["qa"]}],
        "security_record": recs["sec"],
        "artifacts": [
            {"path": "logs/red.log", "sha256": _sha_file(d / "logs" / "red.log")},
            {"path": "logs/green.log", "sha256": _sha_file(d / "logs" / "green.log")},
        ],
        "refs": {"pr": 230, "head": HEAD, "ci_run": 0},
        "approval": None,
        "automation": {
            "name": "sdlc-gate-g5",
            "version": "0.1.0",
            "script_sha256": SCRIPT_SHA,
            "invoked_by": "qa",
            "attempts_log_sha256": None,
        },
        "recorded_by": "writer",
        "prior_attempts": [],
        "supersedes": None,
    }


def _append(d: Path, entry: dict, *, stdin: bool = False):
    if stdin:
        return _run(
            ["append", "--intent-dir", str(d), "--entry", "-"], stdin=json.dumps(entry)
        )
    p = _write(d.parent / "entry.json", json.dumps(entry))
    return _run(["append", "--intent-dir", str(d), "--entry", str(p)])


def _line_sha(line: str) -> str:
    return _sha_bytes(line.encode("utf-8"))


def _lines(d: Path) -> list[str]:
    return (d / "transitions.jsonl").read_text(encoding="utf-8").splitlines()


class TestAppend:
    def test_appends_valid_schema_v1_entry(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        entry = _g5_entry(d)
        entry["actor"]["id"] = "@changful"
        entry["checker"][0]["id"] = "qa-team"
        before = len(_lines(d))

        proc = _append(d, entry, stdin=True)

        assert proc.returncode == 0, proc.stdout + proc.stderr
        lines = _lines(d)
        assert len(lines) == before + 1
        stored = json.loads(lines[-1])
        assert stored["schema_version"] == 1
        assert stored["gate"] == "G5" and stored["verdict"] == "pass"
        assert stored["recorded_by"] == "writer"
        assert stored["actor"]["id"] == "engineering-changful"
        assert stored["checker"][0]["id"] == "qa"
        prev = json.loads(lines[-2])
        assert stored["ts"] <= stored["recorded_at"]
        assert stored["recorded_at"] >= prev["recorded_at"]

    def test_validate_passes_after_append(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        assert _append(d, _g5_entry(d), stdin=True).returncode == 0

        proc = _run(["validate", "--intent-dir", str(d)])

        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = json.loads(proc.stdout)
        assert out["ok"] is True
        assert out["cursor"] == "review"
        assert out["legacy"] is False


class TestRejections:
    """AC-2 negative cases (>=14): each rejected with exit 1, file byte-identical."""

    @staticmethod
    def _mutation(name: str, tmp_path: Path):
        d = _make_intent(tmp_path)
        gates: tuple[str, ...] = ("G0", "G1", "G2", "G3", "G4")
        if name == "sequence_gap":
            gates = ("G0", "G1", "G2", "G3")
        _with_bootstrap(d, gates)
        entry = _g5_entry(d)

        if name == "duplicate_gate_active":
            assert _append(d, _g5_entry(d), stdin=True).returncode == 0
            return d, entry

        if name == "missing_field":
            entry.pop("intent")
        elif name == "artifact_sha_mismatch":
            entry["artifacts"][0]["sha256"] = "0" * 64
        elif name == "actor_eq_checker_alias":
            entry["actor"]["id"] = "@changful"
            entry["checker"][0]["id"] = "engineering-changful"
            entry["checker"][0]["role"] = "qa"
        elif name == "gate_from_to_mismatch":
            entry["from"] = "build"
            entry["to"] = "test"
        elif name == "sequence_gap":
            pass  # bootstrap reduced to G0..G3 (cursor=build); G5 from=test is a gap
        elif name == "role_mismatch":
            entry["actor"]["role"] = "qa"
        elif name == "unknown_identity":
            entry["actor"]["id"] = "nobody-unknown"
        elif name == "path_traversal_dotdot":
            _write(tmp_path / "outside.txt", "outside\n")
            entry["artifacts"].append(
                {
                    "path": "../outside.txt",
                    "sha256": _sha_file(tmp_path / "outside.txt"),
                }
            )
        elif name == "path_absolute":
            entry["artifacts"].append(
                {
                    "path": str(d / "logs" / "red.log"),
                    "sha256": _sha_file(d / "logs" / "red.log"),
                }
            )
        elif name == "symlink_escape":
            outside = _write(tmp_path / "outside.txt", "outside\n")
            link = d / "logs" / "escape.log"
            os.symlink(outside, link)
            entry["artifacts"].append(
                {"path": "logs/escape.log", "sha256": _sha_file(outside)}
            )
        elif name == "ts_gt_recorded_at":
            entry["ts"] = "2099-01-01T00:00:00Z"
        elif name == "recorded_at_decreasing":
            lines = (d / "transitions.jsonl").read_text(encoding="utf-8").splitlines()
            last = json.loads(lines[-1])
            last["recorded_at"] = "2099-01-01T00:00:00Z"
            lines[-1] = json.dumps(last, ensure_ascii=False)
            (d / "transitions.jsonl").write_text(
                "\n".join(lines) + "\n", encoding="utf-8"
            )
        elif name == "verdict_invalid":
            entry["verdict"] = "fail"
        elif name == "schema_version_invalid":
            entry["schema_version"] = 2
        elif name == "supersedes_on_pass":
            entry["supersedes"] = {"sha256": "c" * 64}
        elif name == "supersedes_missing_target":
            entry["verdict"] = "superseded"
            entry["supersedes"] = {"sha256": "c" * 64}
        elif name == "recorded_by_invalid":
            entry["recorded_by"] = "hacker"
        elif name == "prior_attempts_missing":
            entry["prior_attempts"] = [
                {"attempt_id": f"{INTENT}-G5-1", "entry_sha256": "d" * 64}
            ]
        elif name in (
            "supersedes_wrong_gate",
            "supersedes_not_pass",
            "prior_attempts_sha_mismatch",
        ):
            pass  # handled below with extra setup
        else:
            raise AssertionError(f"unknown case {name}")

        if name == "supersedes_wrong_gate":
            _with_bootstrap(d, ("G0", "G1", "G2", "G3", "G4", "G5"))
            lines = _lines(d)
            g4_sha = _line_sha(lines[4])
            entry["verdict"] = "superseded"
            entry["supersedes"] = {"sha256": g4_sha}
        elif name == "supersedes_not_pass":
            lines = _lines(d)
            g5_pass_sha = _line_sha(lines[5]) if len(lines) > 5 else None
            if g5_pass_sha is None:
                assert _append(d, _g5_entry(d), stdin=True).returncode == 0
                lines = _lines(d)
                g5_pass_sha = _line_sha(lines[5])
            sup = {
                "schema_version": 1,
                "ts": "2026-01-03T00:00:00Z",
                "intent": INTENT,
                "gate": "G5",
                "from": "test",
                "to": "review",
                "verdict": "superseded",
                "actor": {
                    "id": "engineering-changful",
                    "role": "engineering",
                    "record": None,
                },
                "checker": [{"id": "qa", "role": "qa", "record": None}],
                "security_record": None,
                "artifacts": [
                    {
                        "path": "logs/red.log",
                        "sha256": _sha_file(d / "logs" / "red.log"),
                    }
                ],
                "refs": {"pr": None, "head": None, "ci_run": None},
                "approval": None,
                "automation": None,
                "recorded_by": "writer",
                "prior_attempts": [],
                "supersedes": {"sha256": g5_pass_sha},
            }
            assert _append(d, sup, stdin=True).returncode == 0
            first_sup_sha = _line_sha(_lines(d)[-1])
            entry["verdict"] = "superseded"
            entry["supersedes"] = {"sha256": first_sup_sha}
        elif name == "prior_attempts_sha_mismatch":
            # create attempt log entry via append-attempt then point at wrong sha
            attempt = {
                "schema_version": 1,
                "attempt_id": f"{INTENT}-G5-1",
                "ts": "2026-01-02T00:00:00Z",
                "intent": INTENT,
                "gate": "G5",
                "from": "test",
                "to": "review",
                "verdict": "blocked",
                "findings": [],
                "inputs": {
                    "facts": {
                        "path": "logs/g0.log",
                        "sha256": _sha_file(d / "logs" / "g0.log"),
                    },
                    "head_sha": HEAD,
                    "pr": 230,
                },
                "assessment_report": {
                    "path": "logs/g0.log",
                    "sha256": _sha_file(d / "logs" / "g0.log"),
                },
                "automation": {
                    "name": "sdlc-gate-g5",
                    "version": "0.1.0",
                    "script_sha256": SCRIPT_SHA,
                    "invoked_by": "qa",
                },
                "actor": {
                    "id": "engineering-changful",
                    "role": "engineering",
                    "record": None,
                },
                "checker": [{"id": "qa", "role": "qa", "record": None}],
                "artifacts": [
                    {"path": "logs/g0.log", "sha256": _sha_file(d / "logs" / "g0.log")}
                ],
            }
            p = _write(d.parent / "attempt.json", json.dumps(attempt))
            ap = _run(["append-attempt", "--intent-dir", str(d), "--entry", str(p)])
            assert ap.returncode == 0, ap.stdout + ap.stderr
            entry["prior_attempts"] = [
                {"attempt_id": f"{INTENT}-G5-1", "entry_sha256": "e" * 64}
            ]
        return d, entry

    @pytest.mark.parametrize(
        "name",
        [
            "missing_field",
            "artifact_sha_mismatch",
            "actor_eq_checker_alias",
            "gate_from_to_mismatch",
            "sequence_gap",
            "duplicate_gate_active",
            "role_mismatch",
            "unknown_identity",
            "path_traversal_dotdot",
            "path_absolute",
            "symlink_escape",
            "ts_gt_recorded_at",
            "recorded_at_decreasing",
            "verdict_invalid",
            "schema_version_invalid",
            "supersedes_on_pass",
            "supersedes_missing_target",
            "supersedes_wrong_gate",
            "supersedes_not_pass",
            "recorded_by_invalid",
            "prior_attempts_missing",
            "prior_attempts_sha_mismatch",
        ],
    )
    def test_rejects_invalid_entry_without_modifying_file(
        self, name: str, tmp_path: Path
    ) -> None:
        d, entry = self._mutation(name, tmp_path)
        before = (d / "transitions.jsonl").read_bytes()

        proc = _append(d, entry, stdin=True)

        assert proc.returncode == 1, (
            f"{name}: rc={proc.returncode} {proc.stdout} {proc.stderr}"
        )
        assert (d / "transitions.jsonl").read_bytes() == before
        assert proc.stdout.strip() or proc.stderr.strip()


class TestSupersede:
    def test_supersede_replays_state_and_allows_new_pass(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        assert _append(d, _g5_entry(d), stdin=True).returncode == 0
        g5_pass_sha = _line_sha(_lines(d)[5])

        sup_entry = _g5_entry(d)
        sup_entry.update(
            {
                "ts": "2026-01-03T00:00:00Z",
                "verdict": "superseded",
                "security_record": None,
                "approval": None,
                "automation": None,
                "actor": {
                    "id": "engineering-changful",
                    "role": "engineering",
                    "record": None,
                },
                "checker": [{"id": "qa", "role": "qa", "record": None}],
                "supersedes": {"sha256": g5_pass_sha},
            }
        )
        proc = _append(d, sup_entry, stdin=True)
        assert proc.returncode == 0, proc.stdout + proc.stderr

        validate = _run(["validate", "--intent-dir", str(d)])
        assert validate.returncode == 0, validate.stdout + validate.stderr
        out = json.loads(validate.stdout)
        assert out["cursor"] == "test"
        assert [a["gate"] for a in out["active"]] == ["G0", "G1", "G2", "G3", "G4"]

        new_pass = _g5_entry(d)
        new_pass["ts"] = "2026-01-04T00:00:00Z"
        proc2 = _append(d, new_pass, stdin=True)
        assert proc2.returncode == 0, proc2.stdout + proc2.stderr
        validate2 = _run(["validate", "--intent-dir", str(d)])
        assert validate2.returncode == 0, validate2.stdout + validate2.stderr
        out2 = json.loads(validate2.stdout)
        assert out2["cursor"] == "review"
        assert [a["gate"] for a in out2["active"]] == [
            "G0",
            "G1",
            "G2",
            "G3",
            "G4",
            "G5",
        ]

    @pytest.mark.parametrize("bad", ["wrong_sha", "wrong_gate", "non_pass_target"])
    def test_supersede_negatives(self, bad: str, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        assert _append(d, _g5_entry(d), stdin=True).returncode == 0
        lines = _lines(d)
        g5_sha = _line_sha(lines[5])

        entry = _g5_entry(d)
        entry.update(
            {
                "ts": "2026-01-03T00:00:00Z",
                "verdict": "superseded",
                "security_record": None,
                "automation": None,
                "actor": {
                    "id": "engineering-changful",
                    "role": "engineering",
                    "record": None,
                },
                "checker": [{"id": "qa", "role": "qa", "record": None}],
                "supersedes": {"sha256": g5_sha},
            }
        )
        if bad == "wrong_sha":
            entry["supersedes"] = {"sha256": "f" * 64}
        elif bad == "wrong_gate":
            entry["supersedes"] = {"sha256": _line_sha(lines[4])}
        elif bad == "non_pass_target":
            # first supersede G5 pass, then supersede the superseded entry
            assert _append(d, entry, stdin=True).returncode == 0
            first_sup_sha = _line_sha(_lines(d)[-1])
            entry["supersedes"] = {"sha256": first_sup_sha}
        before = (d / "transitions.jsonl").read_bytes()
        proc = _append(d, entry, stdin=True)
        assert proc.returncode == 1, f"{bad}: {proc.stdout} {proc.stderr}"
        assert (d / "transitions.jsonl").read_bytes() == before


class TestLegacy:
    def test_legacy_validate_is_separate_and_read_only(self, tmp_path: Path) -> None:
        d = tmp_path / "INT-20261215-01"
        d.mkdir()
        _write(d / "spec.md", "# spec\n")
        f = _write(d / "transitions.jsonl", "\n".join(LEGACY_LINES) + "\n")
        before = f.read_bytes()

        proc = _run(["validate", "--intent-dir", str(d)])

        assert proc.returncode == 0, proc.stdout + proc.stderr
        out = json.loads(proc.stdout)
        assert out["legacy"] is True
        assert isinstance(out["legacy_findings"], list)
        assert out["findings"] == []
        assert f.read_bytes() == before


class TestAppendOnly:
    def test_concurrent_append_one_succeeds_one_rejected(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        entry = _g5_entry(d)
        p = _write(tmp_path / "entry.json", json.dumps(entry))
        cmd = [
            sys.executable,
            str(SCRIPT),
            "append",
            "--intent-dir",
            str(d),
            "--entry",
            str(p),
        ]
        env = dict(os.environ)
        env.pop("PYTEST_ADDOPTS", None)
        p1 = subprocess.Popen(
            cmd,
            cwd=REPO_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
        p2 = subprocess.Popen(
            cmd,
            cwd=REPO_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
        rc1 = p1.wait(timeout=60)
        rc2 = p2.wait(timeout=60)
        assert sorted([rc1, rc2]) == [0, 1], f"rcs={rc1},{rc2}"
        lines = _lines(d)
        assert len(lines) == 6
        for line in lines:
            json.loads(line)
        assert _run(["validate", "--intent-dir", str(d)]).returncode == 0

    def test_rejected_append_is_byte_identical(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        entry = _g5_entry(d)
        entry["verdict"] = "fail"
        before = (d / "transitions.jsonl").read_bytes()
        proc = _append(d, entry, stdin=True)
        assert proc.returncode == 1
        assert (d / "transitions.jsonl").read_bytes() == before

    @pytest.mark.parametrize("sub", ["edit", "delete"])
    def test_cli_has_no_edit_or_delete(self, sub: str) -> None:
        proc = _run([sub])
        assert proc.returncode == 2


class TestExitCodes:
    def test_no_args_usage_error(self) -> None:
        assert _run([]).returncode == 2

    def test_unknown_subcommand_usage_error(self) -> None:
        assert _run(["frobnicate"]).returncode == 2

    def test_missing_intent_dir_is_exit_2(self, tmp_path: Path) -> None:
        proc = _run(["validate", "--intent-dir", str(tmp_path / "missing")])
        assert proc.returncode == 2

    def test_corrupt_transitions_json_is_exit_2(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _write(d / "transitions.jsonl", "{not json}\n")
        proc = _run(["validate", "--intent-dir", str(d)])
        assert proc.returncode == 2

    def test_corrupt_entry_json_is_exit_2(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        bad = _write(tmp_path / "bad.json", "{not json")
        proc = _run(["append", "--intent-dir", str(d), "--entry", str(bad)])
        assert proc.returncode == 2

    def test_missing_config_is_exit_2(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        proc = _run(
            [
                "--config",
                str(tmp_path / "missing-config.json"),
                "validate",
                "--intent-dir",
                str(d),
            ]
        )
        assert proc.returncode == 2

    def test_invalid_config_json_is_exit_2(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        cfg = _write(tmp_path / "bad-config.json", "{oops")
        proc = _run(["--config", str(cfg), "validate", "--intent-dir", str(d)])
        assert proc.returncode == 2

    def test_missing_identities_file_is_exit_2(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        cfg_data = json.loads(
            (REPO_ROOT / "config" / "sdlc-loop.json").read_text(encoding="utf-8")
        )
        cfg_data["identities_file"] = "config/missing-identities-file.json"
        cfg = _write(tmp_path / "cfg.json", json.dumps(cfg_data))
        proc = _run(["--config", str(cfg), "validate", "--intent-dir", str(d)])
        assert proc.returncode == 2

    def test_validation_findings_is_exit_1(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        entry = _g5_entry(d)
        entry["verdict"] = "fail"
        lines = _lines(d) + [json.dumps(entry)]
        _write(d / "transitions.jsonl", "\n".join(lines) + "\n")
        proc = _run(["validate", "--intent-dir", str(d)])
        assert proc.returncode == 1


class TestConfig:
    def test_config_shape_gate_roles_and_gates_disabled(self) -> None:
        cfg = json.loads(
            (REPO_ROOT / "config" / "sdlc-loop.json").read_text(encoding="utf-8")
        )
        assert cfg["schema_version"] == 1
        assert cfg["identities_file"] == "config/sdlc-identities.json"
        assert cfg["rehearsal_manifest"] == "docs/runbooks/rehearsal-manifest.json"
        assert cfg["gates"]["G5"]["required_checks"] == [
            "Tests + Coverage Gate",
            "Config Lint (skills / agents / permissions)",
            "App smoke (ubuntu-latest)",
            "CodeQL",
        ]
        for gate in ("G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8"):
            # N=5 / G2 enabled + G3/G4/G5/G6 re-enabled 2026-12-20 (COO-SIGNOFF
            # 2026-12-19T21:10:47Z, review 5f3fee86…; enabling commit 5ee26d7
            # cites register N=5 entry); G0/G1/G7/G8 remain disabled.
            assert cfg["gates"][gate]["enabled"] is (
                gate in ("G2", "G3", "G4", "G5", "G6")
            )
            roles = cfg["gate_roles"][gate]
            assert roles["maker_roles"]
            assert roles["checker_roles"]
        assert cfg["gate_roles"]["G5"] == {
            "maker_roles": ["engineering"],
            "checker_roles": ["qa"],
        }
        assert cfg["gate_roles"]["G6"]["checker_roles"] == ["reviewer", "cybersec"]
        assert "engineering" in cfg["gate_roles"]["G4"]["maker_roles"]
        assert cfg["security"]["required_gates"] == ["G5", "G6"]

    def test_identities_cover_every_role_in_gate_roles(self) -> None:
        cfg = json.loads(
            (REPO_ROOT / "config" / "sdlc-loop.json").read_text(encoding="utf-8")
        )
        identities = json.loads(
            (REPO_ROOT / cfg["identities_file"]).read_text(encoding="utf-8")
        )
        assert identities["schema_version"] == 1
        idents = identities["identities"]
        assert idents["engineering-changful"]["role"] == "engineering"
        assert idents["qa"]["role"] == "qa"
        assert idents["cybersec-sai"]["role"] == "cybersec"
        assert idents["architect-songsak"]["role"] == "cto"
        assert idents["product-produck"]["role"] == "product"
        assert idents["ceo-tebo"]["role"] == "ceo"
        assert idents["owner-dr-solodev"]["role"] == "owner"
        assert idents["minimal-change-engineer"]["role"] == "reviewer"
        assert idents["devops-automator"]["role"] == "devops-sre"
        assert idents["sre"]["role"] == "sre-monitor"
        roles_present = {v["role"] for v in idents.values()}
        for gate, roles in cfg["gate_roles"].items():
            for role in roles["maker_roles"] + roles["checker_roles"]:
                assert role in roles_present, (
                    f"role {role} ({gate}) missing from identities"
                )
        for ident in idents.values():
            assert isinstance(ident["aliases"], list)
        aliases: list[str] = []
        for ident in idents.values():
            aliases.extend(ident["aliases"])
        assert len(aliases) == len(set(aliases))


class TestSpecVersion:
    def test_missing_spec_header_is_exit_2(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        _write(d / "spec.md", "# spec without version header\n")
        proc = _append(d, _g5_entry(d), stdin=True)
        assert proc.returncode == 2

    def test_unparseable_spec_version_is_exit_2(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        _write(d / "spec.md", "> **Spec version:** vX.Y\n")
        proc = _run(["validate", "--intent-dir", str(d)])
        assert proc.returncode == 2

    def test_missing_spec_file_is_exit_2(self, tmp_path: Path) -> None:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        (d / "spec.md").unlink()
        proc = _run(["validate", "--intent-dir", str(d)])
        assert proc.returncode == 2


class TestRecordCheck:
    """AC-9: structured verifier record backs automated G5/G6 pass (P4-1)."""

    def _setup(self, tmp_path: Path) -> Path:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        return d

    def test_automated_pass_with_valid_structured_record_accepted(
        self, tmp_path: Path
    ) -> None:
        d = self._setup(tmp_path)
        proc = _append(d, _g5_entry(d), stdin=True)
        assert proc.returncode == 0, proc.stdout + proc.stderr

    @pytest.mark.parametrize("which", ["actor", "checker"])
    def test_automated_pass_requires_non_null_records(
        self, which: str, tmp_path: Path
    ) -> None:
        d = self._setup(tmp_path)
        entry = _g5_entry(d)
        if which == "actor":
            entry["actor"]["record"] = None
        else:
            entry["checker"][0]["record"] = None
        proc = _append(d, entry, stdin=True)
        assert proc.returncode == 1, proc.stdout + proc.stderr

    @pytest.mark.parametrize("verdict", ["pass-with-notes", "needs-fix", "veto"])
    def test_non_pass_record_verdict_does_not_back_pass(
        self, verdict: str, tmp_path: Path
    ) -> None:
        d = self._setup(tmp_path)
        entry = _g5_entry(d, qa_verdict=verdict)
        proc = _append(d, entry, stdin=True)
        assert proc.returncode == 1, proc.stdout + proc.stderr

    def test_record_verifier_role_must_be_checker_role(self, tmp_path: Path) -> None:
        d = self._setup(tmp_path)
        entry = _g5_entry(d)
        rec_path = d / "records" / "g5-qa-verdict-2026-12-15.json"
        rec = json.loads(rec_path.read_text(encoding="utf-8"))
        rec["verifier"] = {"id": "minimal-change-engineer", "role": "reviewer"}
        rec_path.write_text(json.dumps(rec), encoding="utf-8")
        entry["checker"][0]["record"]["sha256"] = _sha_file(rec_path)
        proc = _append(d, entry, stdin=True)
        assert proc.returncode == 1, proc.stdout + proc.stderr

    def test_verifier_eq_maker_rejected(self, tmp_path: Path) -> None:
        d = self._setup(tmp_path)
        entry = _g5_entry(d)
        rec_path = d / "records" / "g5-qa-verdict-2026-12-15.json"
        rec = json.loads(rec_path.read_text(encoding="utf-8"))
        rec["maker"] = {"id": "qa", "role": "qa"}
        rec_path.write_text(json.dumps(rec), encoding="utf-8")
        entry["checker"][0]["record"]["sha256"] = _sha_file(rec_path)
        proc = _append(d, entry, stdin=True)
        assert proc.returncode == 1, proc.stdout + proc.stderr

    @pytest.mark.parametrize(
        "field,value",
        [
            ("intent", "INT-20261215-00"),
            ("gate", "G4"),
            ("head_sha", "b" * 40),
            ("spec_version", "v9.9"),
        ],
    )
    def test_record_binding_mismatch_rejected(
        self, field: str, value: str, tmp_path: Path
    ) -> None:
        d = self._setup(tmp_path)
        entry = _g5_entry(d)
        rec_path = d / "records" / "g5-qa-verdict-2026-12-15.json"
        rec = json.loads(rec_path.read_text(encoding="utf-8"))
        rec[field] = value
        rec_path.write_text(json.dumps(rec), encoding="utf-8")
        entry["checker"][0]["record"]["sha256"] = _sha_file(rec_path)
        proc = _append(d, entry, stdin=True)
        assert proc.returncode == 1, proc.stdout + proc.stderr

    def test_checker_record_sha_mismatch_rejected(self, tmp_path: Path) -> None:
        d = self._setup(tmp_path)
        entry = _g5_entry(d)
        entry["checker"][0]["record"]["sha256"] = "0" * 64
        proc = _append(d, entry, stdin=True)
        assert proc.returncode == 1, proc.stdout + proc.stderr

    def test_manual_bootstrap_null_and_md_records_allowed(self, tmp_path: Path) -> None:
        d = self._setup(tmp_path)
        proc = _run(["validate", "--intent-dir", str(d)])
        assert proc.returncode == 0, proc.stdout + proc.stderr

        lines = _lines(d)
        g3 = json.loads(lines[3])
        md = _write(d / "logs" / "g3-review.md", "review notes\n")
        g3["checker"][0]["record"] = {
            "path": "logs/g3-review.md",
            "sha256": _sha_file(md),
        }
        lines[3] = json.dumps(g3, ensure_ascii=False)
        (d / "transitions.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        proc2 = _run(["validate", "--intent-dir", str(d)])
        assert proc2.returncode == 0, proc2.stdout + proc2.stderr

        g3["checker"][0]["record"]["sha256"] = "0" * 64
        lines[3] = json.dumps(g3, ensure_ascii=False)
        (d / "transitions.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        proc3 = _run(["validate", "--intent-dir", str(d)])
        assert proc3.returncode == 1


def _waiver(d: Path, **overrides) -> dict:
    ref = _write(d / "records" / "waiver-owner-2026-12-15.md", "owner waiver\n")
    w = {
        "type": "waiver",
        "approver": "owner-dr-solodev",
        "reason": "accepted risk by Owner",
        "expires_at": "2099-12-31",
        "scope": "G5 security veto",
        "ref": {
            "path": "records/waiver-owner-2026-12-15.md",
            "sha256": _sha_file(ref),
        },
    }
    w.update(overrides)
    return w


class TestSecurityVeto:
    """AC-12 / AC-13: veto blocks unless valid Owner waiver; security_record binding (P4-2)."""

    def _setup(self, tmp_path: Path) -> Path:
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        return d

    class TestBlocks:
        def test_missing_security_record_null_rejected(self, tmp_path: Path) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            entry = _g5_entry(d)
            entry["security_record"] = None
            proc = _append(d, entry, stdin=True)
            assert proc.returncode == 1, proc.stdout + proc.stderr

        def test_missing_security_record_key_rejected(self, tmp_path: Path) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            entry = _g5_entry(d)
            entry.pop("security_record")
            proc = _append(d, entry, stdin=True)
            assert proc.returncode == 1, proc.stdout + proc.stderr

        def test_security_record_file_missing_rejected(self, tmp_path: Path) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            entry = _g5_entry(d)
            entry["security_record"] = {
                "path": "records/nope-cybersec.json",
                "sha256": "a" * 64,
            }
            proc = _append(d, entry, stdin=True)
            assert proc.returncode == 1, proc.stdout + proc.stderr

        def test_security_record_sha_mismatch_rejected(self, tmp_path: Path) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            entry = _g5_entry(d)
            entry["security_record"]["sha256"] = "0" * 64
            proc = _append(d, entry, stdin=True)
            assert proc.returncode == 1, proc.stdout + proc.stderr

        def test_security_record_invalid_json_rejected(self, tmp_path: Path) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            entry = _g5_entry(d)
            bad = _write(d / "records" / "bad-cybersec.json", "{not json")
            entry["security_record"] = {
                "path": "records/bad-cybersec.json",
                "sha256": _sha_file(bad),
            }
            proc = _append(d, entry, stdin=True)
            assert proc.returncode == 1, proc.stdout + proc.stderr

        def test_security_record_wrong_role_rejected(self, tmp_path: Path) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            entry = _g5_entry(d)
            entry["security_record"] = dict(entry["checker"][0]["record"])
            proc = _append(d, entry, stdin=True)
            assert proc.returncode == 1, proc.stdout + proc.stderr

        @pytest.mark.parametrize(
            "field,value",
            [
                ("intent", "INT-20261215-00"),
                ("gate", "G4"),
                ("head_sha", "b" * 40),
                ("spec_version", "v9.9"),
            ],
        )
        def test_security_record_stale_binding_rejected(
            self, field: str, value: str, tmp_path: Path
        ) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            entry = _g5_entry(d)
            sec_path = d / "records" / "g5-cybersec-2026-12-15.json"
            rec = json.loads(sec_path.read_text(encoding="utf-8"))
            rec[field] = value
            sec_path.write_text(json.dumps(rec), encoding="utf-8")
            entry["security_record"]["sha256"] = _sha_file(sec_path)
            proc = _append(d, entry, stdin=True)
            assert proc.returncode == 1, proc.stdout + proc.stderr

        def test_veto_verdict_blocks(self, tmp_path: Path) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            entry = _g5_entry(d, sec_verdict="veto")
            proc = _append(d, entry, stdin=True)
            assert proc.returncode == 1, proc.stdout + proc.stderr

        def test_unresolved_high_critical_blocks(self, tmp_path: Path) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            entry = _g5_entry(d, unresolved=2)
            proc = _append(d, entry, stdin=True)
            assert proc.returncode == 1, proc.stdout + proc.stderr

        def test_validate_rejects_existing_entry_missing_security_record(
            self, tmp_path: Path
        ) -> None:
            d = _make_intent(tmp_path)
            _with_bootstrap(d)
            entry = _g5_entry(d)
            entry.update(
                {
                    "automation": None,
                    "recorded_by": "manual-bootstrap",
                    "security_record": None,
                    "actor": {
                        "id": "engineering-changful",
                        "role": "engineering",
                        "record": None,
                    },
                    "checker": [{"id": "qa", "role": "qa", "record": None}],
                }
            )
            (d / "transitions.jsonl").write_text(
                "\n".join(_lines(d) + [json.dumps(entry)]) + "\n", encoding="utf-8"
            )
            proc = _run(["validate", "--intent-dir", str(d)])
            assert proc.returncode == 1

    class TestAllows:
        def test_valid_security_record_allows_pass(self, tmp_path: Path) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            proc = _append(d, _g5_entry(d), stdin=True)
            assert proc.returncode == 0, proc.stdout + proc.stderr

        def test_veto_with_valid_owner_waiver_allowed(self, tmp_path: Path) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            entry = _g5_entry(d, sec_verdict="veto")
            entry["approval"] = _waiver(d)
            proc = _append(d, entry, stdin=True)
            assert proc.returncode == 0, proc.stdout + proc.stderr

        def test_unresolved_with_valid_owner_waiver_allowed(
            self, tmp_path: Path
        ) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            entry = _g5_entry(d, unresolved=1)
            entry["approval"] = _waiver(d)
            proc = _append(d, entry, stdin=True)
            assert proc.returncode == 0, proc.stdout + proc.stderr

        def test_superseded_does_not_require_security_record(
            self, tmp_path: Path
        ) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            assert _append(d, _g5_entry(d), stdin=True).returncode == 0
            g5_sha = _line_sha(_lines(d)[5])
            sup = _g5_entry(d)
            sup.update(
                {
                    "ts": "2026-01-03T00:00:00Z",
                    "verdict": "superseded",
                    "security_record": None,
                    "automation": None,
                    "actor": {
                        "id": "engineering-changful",
                        "role": "engineering",
                        "record": None,
                    },
                    "checker": [{"id": "qa", "role": "qa", "record": None}],
                    "supersedes": {"sha256": g5_sha},
                }
            )
            proc = _append(d, sup, stdin=True)
            assert proc.returncode == 0, proc.stdout + proc.stderr

        def _g6_entry(self, d: Path, sec_verdict: str = "pass") -> dict:
            reviewer = _base_record(
                gate="G6",
                verifier=("minimal-change-engineer", "reviewer"),
                maker=("qa", "qa"),
                verdict="pass",
            )
            reviewer_path = _write(
                d / "records" / "g6-reviewer-2026-12-15.json",
                json.dumps(reviewer),
            )
            cybersec = _base_record(
                gate="G6",
                verifier=("cybersec-sai", "cybersec"),
                maker=("qa", "qa"),
                verdict=sec_verdict,
                extra={"severity_max": "none", "unresolved_high_critical": 0},
            )
            cybersec_path = _write(
                d / "records" / "g6-cybersec-2026-12-15.json",
                json.dumps(cybersec),
            )
            qa_note = _write(d / "records" / "g6-qa-note.md", "qa evidence\n")
            return {
                "schema_version": 1,
                "ts": "2026-01-05T00:00:00Z",
                "intent": INTENT,
                "gate": "G6",
                "from": "review",
                "to": "deploy",
                "verdict": "pass",
                "actor": {
                    "id": "qa",
                    "role": "qa",
                    "record": {
                        "path": "records/g6-qa-note.md",
                        "sha256": _sha_file(qa_note),
                    },
                },
                "checker": [
                    {
                        "id": "minimal-change-engineer",
                        "role": "reviewer",
                        "record": {
                            "path": "records/g6-reviewer-2026-12-15.json",
                            "sha256": _sha_file(reviewer_path),
                        },
                    },
                    {
                        "id": "cybersec-sai",
                        "role": "cybersec",
                        "record": {
                            "path": "records/g6-cybersec-2026-12-15.json",
                            "sha256": _sha_file(cybersec_path),
                        },
                    },
                ],
                "security_record": {
                    "path": "records/g6-cybersec-2026-12-15.json",
                    "sha256": _sha_file(cybersec_path),
                },
                "artifacts": [
                    {
                        "path": "logs/red.log",
                        "sha256": _sha_file(d / "logs" / "red.log"),
                    }
                ],
                "refs": {"pr": 230, "head": HEAD, "ci_run": 0},
                "approval": None,
                "automation": {
                    "name": "sdlc-gate-g6",
                    "version": "0.1.0",
                    "script_sha256": SCRIPT_SHA,
                    "invoked_by": "qa",
                    "attempts_log_sha256": None,
                },
                "recorded_by": "writer",
                "prior_attempts": [],
                "supersedes": None,
            }

        def test_g6_pass_valid_accepted(self, tmp_path: Path) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            assert _append(d, _g5_entry(d), stdin=True).returncode == 0
            proc = _append(d, self._g6_entry(d), stdin=True)
            assert proc.returncode == 0, proc.stdout + proc.stderr

        def test_g6_veto_blocks(self, tmp_path: Path) -> None:
            d = TestSecurityVeto()._setup(tmp_path)
            assert _append(d, _g5_entry(d), stdin=True).returncode == 0
            proc = _append(d, self._g6_entry(d, sec_verdict="veto"), stdin=True)
            assert proc.returncode == 1, proc.stdout + proc.stderr


class TestWaiver:
    """AC-11: waiver shape, expiry, Owner-only for security waivers (P4-2)."""

    def _base(self, tmp_path: Path):
        d = _make_intent(tmp_path)
        _with_bootstrap(d)
        return d, _g5_entry(d, sec_verdict="veto")

    def test_valid_waiver_allows_veto(self, tmp_path: Path) -> None:
        d, entry = self._base(tmp_path)
        entry["approval"] = _waiver(d)
        proc = _append(d, entry, stdin=True)
        assert proc.returncode == 0, proc.stdout + proc.stderr

    @pytest.mark.parametrize(
        "mutate",
        [
            "missing_approver",
            "missing_reason",
            "missing_expires_at",
            "missing_scope",
            "missing_ref",
            "wrong_type",
            "approver_not_owner",
            "approver_unknown",
            "bad_expires_format",
            "expired",
            "ref_sha_mismatch",
            "ref_missing_file",
        ],
    )
    def test_invalid_waiver_rejected(self, mutate: str, tmp_path: Path) -> None:
        d, entry = self._base(tmp_path)
        w = _waiver(d)
        if mutate.startswith("missing_"):
            key = {
                "missing_approver": "approver",
                "missing_reason": "reason",
                "missing_expires_at": "expires_at",
                "missing_scope": "scope",
                "missing_ref": "ref",
            }[mutate]
            w.pop(key)
        elif mutate == "wrong_type":
            w["type"] = "exception"
        elif mutate == "approver_not_owner":
            w["approver"] = "ceo-tebo"
        elif mutate == "approver_unknown":
            w["approver"] = "nobody"
        elif mutate == "bad_expires_format":
            w["expires_at"] = "31/12/2099"
        elif mutate == "expired":
            w["expires_at"] = "2020-01-01"
        elif mutate == "ref_sha_mismatch":
            w["ref"]["sha256"] = "0" * 64
        elif mutate == "ref_missing_file":
            w["ref"]["path"] = "records/nope-waiver.md"
        entry["approval"] = w
        proc = _append(d, entry, stdin=True)
        assert proc.returncode == 1, f"{mutate}: {proc.stdout} {proc.stderr}"

    def test_now_injectable_is_test_only(self, tmp_path: Path) -> None:
        d, entry = self._base(tmp_path)
        w = _waiver(d)
        w["expires_at"] = "2020-01-01"
        entry["approval"] = w
        p = _write(tmp_path / "entry-waiver.json", json.dumps(entry))
        proc = _run(
            ["append", "--intent-dir", str(d), "--entry", str(p), "--now", "2019-01-01"]
        )
        assert proc.returncode == 2
        proc2 = _run(
            [
                "append",
                "--intent-dir",
                str(d),
                "--entry",
                str(p),
                "--now",
                "2019-01-01",
            ],
            env={"SOLOCORP_SDLC_TEST_ONLY": "1"},
        )
        assert proc2.returncode == 0, proc2.stdout + proc2.stderr
