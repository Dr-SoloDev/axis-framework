"""Prompt registry + A/B assignment + prompt_version metrics (Task #6).

Deterministic: registry ใน tmp_path, hash จริงจากไฟล์จริง,
assignment วัดสัดส่วนจาก 1,000 sessions.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from workers.prompt_registry import (  # noqa: E402
    RegistryError,
    activate,
    assign_variant,
    register_version,
    resolve_prompt,
    verify_all,
)


@pytest.fixture()
def repo(tmp_path):
    """สร้าง repo จำลอง: prompts/ceo-v1.md + ceo-v2.md + registry ว่าง"""
    (tmp_path / "prompts").mkdir()
    (tmp_path / "prompts" / "ceo-v1.md").write_text("CEO prompt v1\n", encoding="utf-8")
    (tmp_path / "prompts" / "ceo-v2.md").write_text(
        "CEO prompt v2 candidate\n", encoding="utf-8"
    )
    reg = tmp_path / "prompts" / "registry.json"
    reg.write_text(json.dumps({"prompts": {}, "experiments": []}), encoding="utf-8")
    return tmp_path, reg


def _register_pair(repo_root, reg):
    register_version(
        "ceo",
        "v1",
        "prompts/ceo-v1.md",
        status="stable",
        registry_path=reg,
        repo_root=repo_root,
    )
    register_version(
        "ceo",
        "v2",
        "prompts/ceo-v2.md",
        status="candidate",
        registry_path=reg,
        repo_root=repo_root,
    )
    activate("ceo", "v1", registry_path=reg, repo_root=repo_root)


class TestRegistry:
    def test_register_computes_real_sha(self, repo):
        root, reg = repo
        meta = register_version(
            "ceo", "v1", "prompts/ceo-v1.md", registry_path=reg, repo_root=root
        )
        expected = hashlib.sha256(b"CEO prompt v1\n").hexdigest()
        assert meta["sha256"] == expected

    def test_duplicate_version_rejected(self, repo):
        root, reg = repo
        register_version(
            "ceo", "v1", "prompts/ceo-v1.md", registry_path=reg, repo_root=root
        )
        with pytest.raises(RegistryError):
            register_version(
                "ceo", "v1", "prompts/ceo-v2.md", registry_path=reg, repo_root=root
            )

    def test_resolve_active_and_verify(self, repo):
        root, reg = repo
        _register_pair(root, reg)
        resolved = resolve_prompt("ceo", registry_path=reg, repo_root=root)
        assert resolved["version"] == "v1"
        assert resolved["text"] == "CEO prompt v1\n"

    def test_tampered_file_fails_closed(self, repo):
        root, reg = repo
        _register_pair(root, reg)
        (root / "prompts" / "ceo-v1.md").write_text("TAMPERED\n", encoding="utf-8")
        with pytest.raises(RegistryError):
            resolve_prompt("ceo", "v1", registry_path=reg, repo_root=root)
        problems = verify_all(registry_path=reg, repo_root=root)
        assert any(p["problem"] == "sha256 mismatch" for p in problems)

    def test_activate_switches_and_rejects_tampered(self, repo):
        root, reg = repo
        _register_pair(root, reg)
        resolved = activate("ceo", "v2", registry_path=reg, repo_root=root)
        assert resolved["version"] == "v2"
        assert (
            resolve_prompt("ceo", registry_path=reg, repo_root=root)["version"] == "v2"
        )
        (root / "prompts" / "ceo-v1.md").write_text("TAMPERED\n", encoding="utf-8")
        with pytest.raises(RegistryError):
            activate("ceo", "v1", registry_path=reg, repo_root=root)

    def test_verify_all_clean(self, repo):
        root, reg = repo
        _register_pair(root, reg)
        assert verify_all(registry_path=reg, repo_root=root) == []


class TestAssignVariant:
    VARIANTS = [{"version": "v1", "weight": 50}, {"version": "v2", "weight": 50}]

    def test_deterministic(self):
        a = assign_variant("exp-1", "ses_abc", self.VARIANTS)
        b = assign_variant("exp-1", "ses_abc", self.VARIANTS)
        assert a == b

    def test_distribution_roughly_weights(self):
        counts = {"v1": 0, "v2": 0}
        for i in range(1000):
            counts[assign_variant("exp-1", f"ses_{i}", self.VARIANTS)] += 1
        assert 400 <= counts["v1"] <= 600
        assert 400 <= counts["v2"] <= 600

    def test_weights_must_sum_100(self):
        with pytest.raises(RegistryError):
            assign_variant("exp-1", "ses_x", [{"version": "v1", "weight": 30}])

    def test_empty_variants_rejected(self):
        with pytest.raises(RegistryError):
            assign_variant("exp-1", "ses_x", [])


class TestPromptVersionMetrics:
    def test_by_prompt_version_grouping(self):
        from workers.llm_metrics import summarize

        entries = [
            {"ok": True, "duration_ms": 100, "prompt_version": "v1", "cost": 0.001},
            {"ok": True, "duration_ms": 300, "prompt_version": "v1", "cost": 0.001},
            {
                "ok": False,
                "duration_ms": 0,
                "prompt_version": "v2",
                "error": "boom",
                "cost": 0,
            },
            {"ok": True, "duration_ms": 100, "cost": 0.001},  # ไม่มี version
        ]
        s = summarize(entries, days=7)
        assert s["by_prompt_version"]["v1"]["calls"] == 2
        assert s["by_prompt_version"]["v1"]["error_rate"] == 0.0
        assert s["by_prompt_version"]["v2"]["error_rate"] == 1.0
        assert s["by_prompt_version"]["unversioned"]["calls"] == 1

    def test_record_call_includes_prompt_version(self, monkeypatch):
        import workers.llm_provider as lp

        captured = {}
        monkeypatch.setattr(
            lp.token_ledger, "record", lambda entry: captured.update(entry)
        )
        lp._record_call(
            "tester", "m", "ses_test", {}, 123, ok=True, prompt_version="ceo@v2"
        )
        assert captured["prompt_version"] == "ceo@v2"


class TestRealRegistry:
    def test_repo_registry_verifies(self):
        from workers.prompt_registry import DEFAULT_REGISTRY

        assert DEFAULT_REGISTRY.exists()
        assert verify_all() == []
        resolved = resolve_prompt("ceo")
        assert resolved["version"] == "v1"
        assert "AXIS CEO" in resolved["text"]
