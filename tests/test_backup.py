"""Backup and restore tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from zenith.core.backup import BackupService
from zenith.core.errors import BackupError


def test_manual_backup_creates_file(retail_install):
    service = BackupService(retail_install.paths.database_file, retail_install.paths.backups)
    info = service.create_backup(reason="manual")
    assert info is not None
    assert info.path.exists()
    assert info.size_bytes > 0
    assert len(info.checksum) == 64
    assert service.has_recent_backup()


def test_restore_validation_rejects_non_database(retail_install, tmp_path):
    service = BackupService(retail_install.paths.database_file, retail_install.paths.backups)
    bogus = tmp_path / "not_a_db.zbak"
    bogus.write_text("this is not a sqlite database")
    result = service.validate_restore(bogus)
    assert not result.ok
    with pytest.raises(BackupError):
        service.restore(bogus)


def test_restore_validation_accepts_real_backup(retail_install):
    service = BackupService(retail_install.paths.database_file, retail_install.paths.backups)
    info = service.create_backup(reason="manual")
    result = service.validate_restore(info.path)
    assert result.ok


def test_restore_replaces_database(retail_install):
    service = BackupService(retail_install.paths.database_file, retail_install.paths.backups)
    info = service.create_backup(reason="manual")
    # Restoring the valid backup over itself must succeed and keep data intact.
    service.restore(info.path)
    assert retail_install.paths.database_file.exists()
