"""核心逻辑单元测试（仅在 Windows 上运行）。"""

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

winreg = pytest.importorskip("winreg")

import PrinterShareFixer as psf  # noqa: E402


def test_version_matches_pyproject():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"', text, re.MULTILINE)
    assert match is not None
    assert match.group(1) == psf.__version__


def test_all_fixes_metadata():
    assert len(psf.ALL_FIXES) == 14
    names = [item.name for item in psf.ALL_FIXES]
    assert len(names) == len(set(names))
    for item in psf.ALL_FIXES:
        assert callable(item.func)
        assert item.description
        assert item.risk in {psf.RISK_LOW, psf.RISK_MEDIUM, psf.RISK_HIGH}


def test_dangerous_firewall_fix_is_disabled_by_default():
    firewall_item = next(item for item in psf.ALL_FIXES if item.name == "关闭 Defender 防火墙")
    assert firewall_item.risk == psf.RISK_HIGH
    assert firewall_item.default_enabled is False
    assert all(item.default_enabled for item in psf.ALL_FIXES if item is not firewall_item)


def test_split_reg_path():
    root, sub_key = psf.split_reg_path(r"HKLM\Software\Test")
    assert root == winreg.HKEY_LOCAL_MACHINE
    assert sub_key == r"Software\Test"

    root, sub_key = psf.split_reg_path(r"HKCU\Software\Test")
    assert root == winreg.HKEY_CURRENT_USER
    assert sub_key == r"Software\Test"

    with pytest.raises(ValueError):
        psf.split_reg_path(r"BADROOT\Software\Test")


def test_reg_set_dword_writes_value(monkeypatch):
    calls = {}
    fake_key = object()

    def fake_create_key(root, sub_key):
        calls["create"] = (root, sub_key)
        return fake_key

    def fake_set_value(key, name, reserved, value_type, data):
        calls["set"] = (key, name, reserved, value_type, data)

    monkeypatch.setattr(psf.winreg, "CreateKey", fake_create_key)
    monkeypatch.setattr(psf.winreg, "SetValueEx", fake_set_value)
    monkeypatch.setattr(psf.winreg, "CloseKey", lambda key: calls.setdefault("closed", key))

    assert psf.reg_set_dword(r"HKLM\Software\Test", "Flag", 1) is True
    assert calls["create"] == (winreg.HKEY_LOCAL_MACHINE, r"Software\Test")
    assert calls["set"] == (fake_key, "Flag", 0, winreg.REG_DWORD, 1)
    assert calls["closed"] is fake_key


def test_reg_set_sz_writes_string(monkeypatch):
    calls = {}
    fake_key = object()

    monkeypatch.setattr(psf.winreg, "CreateKey", lambda root, sub_key: fake_key)
    monkeypatch.setattr(
        psf.winreg,
        "SetValueEx",
        lambda key, name, reserved, value_type, data: calls.update({"set": (key, name, reserved, value_type, data)}),
    )
    monkeypatch.setattr(psf.winreg, "CloseKey", lambda key: None)

    assert psf.reg_set_sz(r"HKCU\Software\Test", "Mode", "Auto") is True
    assert calls["set"] == (fake_key, "Mode", 0, winreg.REG_SZ, "Auto")


def test_reg_delete_missing_value_is_ok(monkeypatch):
    def raise_missing(*args, **kwargs):
        raise FileNotFoundError

    monkeypatch.setattr(psf.winreg, "OpenKey", raise_missing)
    assert psf.reg_delete(r"HKLM\Software\Test", "Missing") is True


def test_resource_path_points_to_existing_icon():
    icon = Path(psf.resource_path("assets/icon.ico"))
    assert icon.is_file()


def test_main_version_flag(capsys):
    assert psf.main(["--version"]) == 0
    assert psf.__version__ in capsys.readouterr().out


def test_run_cmd_returns_completed_process():
    result = psf.run_cmd("cmd /c echo hello", suppress_error=True)
    assert result is not None
    assert result.returncode == 0
    assert "hello" in result.stdout
