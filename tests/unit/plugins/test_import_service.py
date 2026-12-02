import io
from pathlib import Path
from typing import cast
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError
from app.models.plugin import PluginStatus
from app.plugins.packaging import package_plugin
from app.schemas.plugin import PluginInstallRead
from app.services.activity_log_service import ActivityLogService
from app.services.plugin_import_service import PluginImportService
from app.services.plugin_install_service import PluginInstallService
from tests.unit.plugins.conftest import PluginStatusTable, PluginWriter, super_admin

KEY = "widgets"


def _package(write_plugin: PluginWriter, tmp_path: Path) -> bytes:
    write_plugin(KEY)
    result = package_plugin(tmp_path / "plugins", KEY, tmp_path / "dist")
    return result.path.read_bytes()


def _upload(data: bytes) -> UploadFile:
    return UploadFile(file=io.BytesIO(data), filename=f"{KEY}-1.0.0.zip")


def _service(target: Path) -> PluginImportService:
    settings = get_settings().model_copy(update={"plugins_dir": str(target)})
    return PluginImportService(cast(Session, MagicMock()), settings)


def _import(service: PluginImportService, data: bytes) -> None:
    service.import_package(_upload(data), FastAPI(), super_admin(), None, None)


@pytest.fixture
def installed_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    result = PluginInstallRead(
        key=KEY, version="1.0.0", outcome="installed", loaded=True, enabled=False, next_step=""
    )
    monkeypatch.setattr(PluginInstallService, "install", lambda *_args: result)
    monkeypatch.setattr(ActivityLogService, "log", lambda *_args, **_kwargs: None)


@pytest.mark.usefixtures("installed_ok")
def test_import_overwrites_leftover_files_of_an_unregistered_plugin(
    write_plugin: PluginWriter, tmp_path: Path, plugin_status: PluginStatusTable
) -> None:
    data = _package(write_plugin, tmp_path)
    target = tmp_path / "staging-plugins"
    leftover = target / "product" / KEY
    leftover.mkdir(parents=True)
    (leftover / "stale.txt").write_text("old")

    _import(_service(target), data)

    assert (leftover / "plugin.toml").is_file()
    assert not (leftover / "stale.txt").exists()


@pytest.mark.usefixtures("installed_ok")
def test_import_still_refuses_a_registered_plugin(
    write_plugin: PluginWriter, tmp_path: Path, plugin_status: PluginStatusTable
) -> None:
    data = _package(write_plugin, tmp_path)
    plugin_status.set(KEY, PluginStatus.DISABLED)

    with pytest.raises(ConflictError):
        _import(_service(tmp_path / "staging-plugins"), data)


def test_import_removes_extracted_files_when_install_crashes(
    write_plugin: PluginWriter,
    tmp_path: Path,
    plugin_status: PluginStatusTable,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    data = _package(write_plugin, tmp_path)
    target = tmp_path / "staging-plugins"

    def crash(*_args: object) -> PluginInstallRead:
        raise RuntimeError("boom")

    monkeypatch.setattr(PluginInstallService, "install", crash)

    with pytest.raises(RuntimeError):
        _import(_service(target), data)

    assert not (target / "product" / KEY).exists()
