from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
PACKAGE_ROOT = WORKSPACE_ROOT / "engineering-calculation-system"
TOOLS_ROOT = PACKAGE_ROOT / "tools"
if str(TOOLS_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLS_ROOT))

from installer_gui import agents, config, deployer, detector  # noqa: E402
from installer_gui.platform_contracts import CONTRACTS, CORE_FORBIDDEN_PATH_PARTS  # noqa: E402


def test_source_console_reports_missing_qt_without_prompting_when_redirected() -> None:
    result = subprocess.run(
        [sys.executable, "-S", str(TOOLS_ROOT / "installer_gui/app.py")],
        input="", capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 1
    assert "python -m pip install PySide6" in result.stderr
    assert "Traceback" not in result.stderr


def _touch(root: Path, relative: str) -> Path:
    path = root / Path(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("sentinel\n", encoding="utf-8")
    return path


def _write_codex_profile(root: Path) -> None:
    _touch(root, ".codex-plugin/plugin.json")
    _touch(root, "skills/engineering-calculation-system/SKILL.md")
    _touch(root, "skills/engineering-calculation-system/shared/codex-plugin-adapter.md")


def test_agent_specs_reuse_platform_contracts() -> None:
    specs = agents.rebuild_specs()

    assert [spec.name for spec in specs] == [contract.name for contract in CONTRACTS]
    for spec, contract in zip(specs, CONTRACTS):
        assert spec.icon == contract.icon
        assert spec.kind == contract.kind
        assert spec.default_root_fn is contract.default_root_fn
        assert spec.needs_profiles == contract.needs_profiles


def test_codex_contract_targets_plugin_not_legacy_skill() -> None:
    codex = next(contract for contract in CONTRACTS if contract.name == "codex")

    assert codex.needs_profiles == ("codex-plugin",)
    assert codex.sentinel_mode == "all"
    assert ".codex-plugin/plugin.json" in codex.sentinel_paths
    assert "skills/engineering-calculation-system/SKILL.md" in codex.sentinel_paths
    assert "SKILL.md" not in codex.sentinel_paths


def test_detector_sentinel_modes_follow_contracts(tmp_path: Path) -> None:
    for contract in CONTRACTS:
        root = tmp_path / "profiles" / "web" if contract.name == "deepseek-harness" else tmp_path / contract.name
        ok, _detail = detector.skill_deployed(contract.name, root)
        assert not ok

        if contract.sentinel_mode == "all":
            for relative in contract.sentinel_paths[:-1]:
                _touch(root, relative)
            ok, _detail = detector.skill_deployed(contract.name, root)
            assert not ok
            _touch(root, contract.sentinel_paths[-1])
        else:
            _touch(root, contract.sentinel_paths[0])

        if contract.name == "deepseek-harness":
            from installer_gui.dsh import PACKAGE_NAME
            (root / "package.json").write_text(json.dumps({"dependencies": {PACKAGE_NAME: "file:bundle"}, "dsh": {"profile": {"bundles": [PACKAGE_NAME]}}}), encoding="utf-8")
        ok, detail = detector.skill_deployed(contract.name, root)
        assert ok, detail


def test_contract_profiles_are_declared_in_release_config() -> None:
    config = json.loads((TOOLS_ROOT / "release_config.json").read_text(encoding="utf-8"))
    declared = set(config["profiles"])
    referenced = {profile for contract in CONTRACTS for profile in contract.needs_profiles}
    referenced.update(
        copy.profile
        for contract in CONTRACTS
        if contract.project_overlay is not None
        for copy in contract.project_overlay.copies
    )

    assert referenced <= declared


def test_app_config_persists_agent_roots(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config_file = tmp_path / "config.json"
    monkeypatch.setattr(config, "_CONFIG_FILE", config_file)
    saved = config.AppConfig(
        language="zh",
        repo_root="D:/repo",
        theme="Dark",
        agent_roots={
            "qoder": "D:/Users/example/.qoder",
            "qoder-project": "D:/Projects/qoder-app",
            "qodercn": "D:/Users/example/.lingma",
            "qodercn-project": "D:/Projects/qodercn-app",
        },
    )

    saved.save()
    loaded = config.AppConfig.load()

    assert loaded.agent_roots == saved.agent_roots


def test_app_config_ignores_invalid_agent_roots(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config_file = tmp_path / "config.json"
    monkeypatch.setattr(config, "_CONFIG_FILE", config_file)
    config_file.write_text(
        json.dumps(
            {
                "language": "en",
                "agent_roots": {
                    "qoder": "D:/Users/example/.qoder",
                    "qoder-project": 42,
                },
            }
        ),
        encoding="utf-8",
    )

    loaded = config.AppConfig.load()

    assert loaded.agent_roots == {"qoder": "D:/Users/example/.qoder"}


def test_app_config_recovers_invalid_shape_and_preferences(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config_file = tmp_path / "config.json"
    monkeypatch.setattr(config, "_CONFIG_FILE", config_file)
    config_file.write_text("[]", encoding="utf-8")
    assert config.AppConfig.load() == config.AppConfig()
    config_file.write_text(json.dumps({"language": "invalid", "repo_root": 42, "theme": "invalid"}), encoding="utf-8")
    loaded = config.AppConfig.load()
    assert loaded.language == config.default_language() and loaded.repo_root == "" and loaded.theme == "System"


def test_project_contracts_declare_overlay_boundaries() -> None:
    for contract in CONTRACTS:
        if contract.kind != "project":
            continue
        assert contract.project_overlay is not None
        assert contract.project_overlay.copies
        assert contract.project_overlay.uninstall_paths
        copy_profiles = {copy.profile for copy in contract.project_overlay.copies}
        assert copy_profiles <= set(contract.needs_profiles)
        if contract.project_overlay.include_core:
            assert "core" in contract.needs_profiles


def test_core_source_keeps_platform_install_markers_out() -> None:
    core_root = PACKAGE_ROOT / "core" / "engineering-calculation-system"
    offenders = []
    for path in core_root.rglob("*"):
        rel = path.relative_to(core_root)
        if any(part in CORE_FORBIDDEN_PATH_PARTS for part in rel.parts):
            offenders.append(rel.as_posix())

    assert offenders == []


def test_ensure_profiles_rebuilds_incomplete_codex_profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    profile_root = tmp_path / "dist" / "codex-plugin" / "engineering-calculation-system"
    profile_root.mkdir(parents=True)
    monkeypatch.setattr(deployer, "DIST_CODEX_PLUGIN", profile_root)

    built: list[tuple[str, ...]] = []

    def fake_build_profiles(
        profiles: tuple[str, ...],
        *,
        log: deployer.LogFn,
        progress: deployer.ProgressFn,
    ) -> None:
        built.append(profiles)
        _write_codex_profile(profile_root)

    monkeypatch.setattr(deployer, "build_profiles", fake_build_profiles)

    deployer.ensure_profiles(("codex-plugin",), log=lambda _message: None, progress=lambda _value, _message: None)

    assert built == [("codex-plugin",)]


def test_ensure_profiles_skips_complete_codex_profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    profile_root = tmp_path / "dist" / "codex-plugin" / "engineering-calculation-system"
    _write_codex_profile(profile_root)
    monkeypatch.setattr(deployer, "DIST_CODEX_PLUGIN", profile_root)

    def fail_build_profiles(
        profiles: tuple[str, ...],
        *,
        log: deployer.LogFn,
        progress: deployer.ProgressFn,
    ) -> None:
        raise AssertionError(f"unexpected rebuild: {profiles}")

    monkeypatch.setattr(deployer, "build_profiles", fail_build_profiles)

    deployer.ensure_profiles(("codex-plugin",), log=lambda _message: None, progress=lambda _value, _message: None)


def test_codex_deploy_verify_uninstall_round_trip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    profile_root = tmp_path / "dist" / "codex-plugin" / "engineering-calculation-system"
    target = tmp_path / "codex-install"
    _write_codex_profile(profile_root)
    monkeypatch.setattr(deployer, "DIST_CODEX_PLUGIN", profile_root)
    monkeypatch.setattr(
        deployer,
        "ensure_profiles",
        lambda _profiles, *, log, progress: None,
    )
    ctx = deployer.DeployContext(
        install_root=target,
        log=lambda _message: None,
        progress=lambda _value, _message: None,
    )

    deployer.deploy_codex(ctx)

    assert deployer.verify_codex(ctx)
    assert (target / ".codex-plugin" / "plugin.json").is_file()

    deployer.uninstall_codex(ctx)

    assert not target.exists()


def test_codex_uninstall_rejects_missing_manifest(tmp_path: Path) -> None:
    target = tmp_path / "codex-install"
    _touch(target, "skills/engineering-calculation-system/SKILL.md")
    ctx = deployer.DeployContext(
        install_root=target,
        log=lambda _message: None,
        progress=lambda _value, _message: None,
    )

    with pytest.raises(deployer.DeployError):
        deployer.uninstall_codex(ctx)

    assert target.exists()


def test_adapter_sources_keep_platform_markers_scoped() -> None:
    rules = {
        PACKAGE_ROOT / "adapter_sources" / "light": {
            ".lingma",
            ".qoder",
            ".qodercn",
            ".qoder-plugin",
            ".zcode-plugin",
            "marketplace.json",
            "qoder.md",
        },
        PACKAGE_ROOT / "adapter_sources" / "qoder": {
            ".agents",
            ".lingma",
            ".opencode",
            ".qodercn",
            ".qoder-plugin",
            ".trae",
            ".zcode-plugin",
            "marketplace.json",
            "qoder.md",
        },
    }

    offenders = []
    for root, forbidden in rules.items():
        for path in root.rglob("*"):
            rel = path.relative_to(root)
            if any(part in forbidden for part in rel.parts):
                offenders.append(f"{root.name}/{rel.as_posix()}")

    assert offenders == []
