"""書込み操作 §4・6 の排他、原本の保持、確定前後の失敗。"""

import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from bitz.writestore import locked, StoreError


class StoreTests(unittest.TestCase):
    relative = ".spec/tasks/TASK-001.md"

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / self.relative
        self.path.parent.mkdir(parents=True)

    def test_exclusion_does_not_leave_lock_files(self):
        with locked(self.root, False):
            with self.assertRaises(StoreError) as caught:
                with locked(self.root, False):
                    self.fail("排他を取得できてしまった")
            self.assertEqual(caught.exception.code, 2)
        with locked(self.root, False):
            self.assertEqual(list(self.root.iterdir()), [self.root / ".spec"])

    def test_exclusion_not_available(self):
        with patch("fcntl.flock", side_effect=OSError), self.assertRaises(StoreError) as caught:
            with locked(self.root, False):
                self.fail()
        self.assertEqual(caught.exception.code, 3)

    def test_create_update_and_dry_run(self):
        with locked(self.root, False) as store:
            store.save(self.relative, None, b"one")
        self.path.chmod(0o640)
        for dry_run in (True, False):
            with locked(self.root, dry_run) as store:
                store.save(self.relative, store.read(self.relative), b"two")
            self.assertEqual(self.path.read_bytes(), b"one" if dry_run else b"two")
            self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o640)
            self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_initialization(self):
        root = self.root / "empty"
        root.mkdir()
        with locked(root, True) as store:
            store.save(".spec/bitz.yaml", None, b"config")
        self.assertEqual(list(root.iterdir()), [])
        with locked(root, False) as store:
            store.save(".spec/bitz.yaml", None, b"config")
        self.assertEqual((root / ".spec/bitz.yaml").read_bytes(), b"config")
        with self.assertRaises(StoreError) as caught, locked(self.root, False) as store:
            store.save(".spec/bitz.yaml", None, b"config")
        self.assertEqual(caught.exception.code, 2)
        self.assertFalse((self.root / ".spec/bitz.yaml").exists())

    def test_open_failure_after_mkdir_cleans_only_new_directory(self):
        original_open = os.open
        for change in ("denied", "swapped"):
            root = self.root / change
            root.mkdir()
            spec = root / ".spec"

            def fail_reopen(name, flags, **kwargs):
                if name == ".spec" and spec.exists():
                    if change == "swapped":
                        spec.rename(root / "moved")
                        spec.mkdir()
                    raise PermissionError
                return original_open(name, flags, **kwargs)

            with self.subTest(change=change), patch("os.open", side_effect=fail_reopen):
                with self.assertRaises(StoreError) as caught, locked(root, False) as store:
                    store.save(".spec/bitz.yaml", None, b"config")
                self.assertEqual(caught.exception.code, 3)
                self.assertFalse(caught.exception.committed)
                self.assertEqual(spec.is_dir(), change == "swapped")

    def test_new_document_directory_open_failure_keeps_spec(self):
        original_open = os.open
        directory = self.root / ".spec/technical"

        def fail_reopen(name, flags, **kwargs):
            if name == "technical" and directory.exists():
                raise PermissionError
            return original_open(name, flags, **kwargs)

        with patch("os.open", side_effect=fail_reopen), self.assertRaises(StoreError):
            with locked(self.root, False) as store:
                store.save(".spec/technical/TECH-001.md", None, b"data")
        self.assertEqual(list((self.root / ".spec").iterdir()), [self.path.parent])

    def test_invalid_paths(self):
        for path in ("../other", ".spec/../other", "/outside", ".spec//a", ".spec/.", ".spec/a\0b"):
            with self.subTest(path=path), self.assertRaises(StoreError), locked(self.root, False) as store:
                store.save(path, None, b"data")

    def test_links_and_nonregular_files(self):
        outside = self.root / "outside"
        outside.write_bytes(b"outside")
        self.path.symlink_to(outside)
        with self.assertRaises(StoreError), locked(self.root, False) as store:
            store.read(self.relative)
        self.path.unlink()
        os.mkfifo(self.path)
        with self.assertRaises(StoreError), locked(self.root, False) as store:
            store.read(self.relative)
        self.assertEqual(outside.read_bytes(), b"outside")
        (self.root / ".spec/technical").symlink_to(self.root)
        with self.assertRaises(StoreError), locked(self.root, False) as store:
            store.save(".spec/technical/TECH-001.md", None, b"data")
        self.assertFalse((self.root / "TECH-001.md").exists())

    def test_failure_before_commit_cleans_new_directory(self):
        for operation in ("fsync", "link"):
            with self.subTest(operation=operation):
                with patch("os." + operation, side_effect=OSError), self.assertRaises(StoreError) as caught:
                    with locked(self.root, False) as store:
                        store.save(".spec/technical/TECH-001.md", None, b"data")
                self.assertFalse(caught.exception.committed)
                self.assertFalse((self.root / ".spec/technical").exists())

    def test_replace_failure_keeps_original(self):
        self.path.write_bytes(b"original")
        with patch("os.replace", side_effect=OSError), self.assertRaises(StoreError) as caught:
            with locked(self.root, False) as store:
                store.save(self.relative, store.read(self.relative), b"changed")
        self.assertFalse(caught.exception.committed)
        self.assertEqual(self.path.read_bytes(), b"original")
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_changes_while_writing(self):
        for changed in (True, False):
            def change(_fd):
                if changed:
                    self.path.write_bytes(b"external")
                else:
                    replacement = self.root / "replacement"
                    replacement.write_bytes(b"original")
                    replacement.replace(self.path)

            self.path.write_bytes(b"original")
            with patch("os.fsync", side_effect=change), self.assertRaises(StoreError) as caught:
                with locked(self.root, False) as store:
                    store.save(self.relative, store.read(self.relative), b"changed")
            self.assertFalse(caught.exception.committed)
            self.assertEqual(self.path.read_bytes(), b"external" if changed else b"original")
            self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_exclusive_create(self):
        def create(_fd):
            self.path.write_bytes(b"external")

        with patch("os.fsync", side_effect=create), self.assertRaises(StoreError) as caught:
            with locked(self.root, False) as store:
                store.save(self.relative, None, b"new")
        self.assertFalse(caught.exception.committed)
        self.assertEqual(self.path.read_bytes(), b"external")
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_directory_swapped_during_write(self):
        previous = self.root / "original"

        def swap(_fd):
            self.path.parent.rename(previous)
            self.path.parent.symlink_to(self.root)

        with patch("os.fsync", side_effect=swap), self.assertRaises(StoreError) as caught:
            with locked(self.root, False) as store:
                store.save(self.relative, None, b"new")
        self.assertFalse(caught.exception.committed)
        self.assertEqual(list(previous.iterdir()), [])
        self.assertFalse((self.root / self.path.name).exists())

    def test_error_after_commit_is_reported(self):
        unlink = os.unlink

        def fail_after_unlink(*args, **kwargs):
            unlink(*args, **kwargs)
            raise OSError

        with patch("os.unlink", side_effect=fail_after_unlink), self.assertRaises(StoreError) as caught:
            with locked(self.root, False) as store:
                store.save(self.relative, None, b"new")
        self.assertTrue(caught.exception.committed)
        self.assertEqual(self.path.read_bytes(), b"new")
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])
