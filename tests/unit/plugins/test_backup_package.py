from pathlib import Path

from app.plugins.packaging import back_up_plugin, package_plugin
from tests.unit.plugins.conftest import PluginWriter

KEY = "backupdemo"


def test_backup_writes_an_archive_when_none_exists(
    write_plugin: PluginWriter, plugins_dir: Path, tmp_path: Path
) -> None:
    write_plugin(KEY)
    result = back_up_plugin(plugins_dir, KEY, tmp_path / "packages")
    assert result.path.is_file()


def test_backup_leaves_an_existing_archive_untouched_even_when_files_differ(
    write_plugin: PluginWriter, plugins_dir: Path, tmp_path: Path
) -> None:
    root = write_plugin(KEY)
    packages = tmp_path / "packages"
    archive = package_plugin(plugins_dir, KEY, packages).path
    original = archive.read_bytes()
    stamp = archive.stat().st_mtime_ns
    (root / "extra.py").write_text("VALUE = 1\n")
    result = back_up_plugin(plugins_dir, KEY, packages)
    assert result.path == archive
    assert archive.read_bytes() == original
    assert archive.stat().st_mtime_ns == stamp


def test_backup_leaves_an_unreadable_archive_untouched(
    write_plugin: PluginWriter, plugins_dir: Path, tmp_path: Path
) -> None:
    write_plugin(KEY)
    packages = tmp_path / "packages"
    archive = packages / KEY / f"{KEY}-1.0.0.zip"
    archive.parent.mkdir(parents=True)
    archive.write_bytes(b"not a zip")
    back_up_plugin(plugins_dir, KEY, packages)
    assert archive.read_bytes() == b"not a zip"
