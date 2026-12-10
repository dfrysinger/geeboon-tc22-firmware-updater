import contextlib
import io
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import geeboon_flash as flash
import geeboon_layout as layout
import geeboon_replay_image as replay
from geeboon_layout import clean_image


class LayoutTests(unittest.TestCase):
    def test_public_replay_cli_needs_no_capture(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            package = folder / "test.bin"
            package.write_bytes(bytes([0xA5]) * replay.FIRMWARE_SIZE)
            output = folder / "replay.img"
            subprocess.run(
                [sys.executable, str(Path(replay.__file__)), str(package), str(output)],
                check=True, capture_output=True,
            )
            data = output.read_bytes()
            self.assertEqual(len(data), replay.IMAGE_SIZE)
            self.assertEqual(
                data[52 * replay.SECTOR:52 * replay.SECTOR + replay.FIRMWARE_SIZE],
                package.read_bytes(),
            )

    def test_stock_and_alternate_layout(self):
        image = clean_image()
        package = bytes([0xA5]) * replay.FIRMWARE_SIZE
        for alternate, start in ((False, 52), (True, 40)):
            with self.subTest(start=start):
                plan = flash.prepare(image, package, alternate_layout=alternate)
                self.assertEqual(plan[4][0], start)
                self.assertEqual(b"".join(data for _, data in plan[4:-2]), package + bytes(256))
                self.assertTrue(all(lba * replay.SECTOR + len(data) <= len(image) for lba, data in plan))

    def test_theme_uses_gbn_directory_template(self):
        package = bytes([0xA5]) * (replay.FIRMWARE_SIZE + flash.HEADER_SIZE)
        plan = flash.prepare(clean_image(), package, theme=True)
        self.assertIn(b"BLACK-~1GBN", plan[1][1])
        self.assertEqual(b"".join(data for _, data in plan[4:-2]), package + bytes(256))

    def test_unexpected_media_metadata_is_rejected(self):
        image = bytearray(clean_image())
        struct.pack_into("<I", image, 28 * replay.SECTOR + 28, 20)
        with self.assertRaisesRegex(ValueError, "base directory metadata"):
            flash.prepare(image)

    def test_live_fat_rejects_allocation_outside_reported_media(self):
        image = bytearray(clean_image())
        fat = bytearray(layout.CLEAN_FAT)
        replay.set_fat12_entry(fat, 57, 0xFFF)
        image[2 * replay.SECTOR:3 * replay.SECTOR] = fat
        with self.assertRaisesRegex(ValueError, "not a supported clean snapshot"):
            flash.prepare(image)

    def test_existing_image_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "existing.img"
            target.write_bytes(b"original")
            with self.assertRaises(FileExistsError):
                replay.write_image(target, clean_image(), [])
            self.assertEqual(target.read_bytes(), b"original")

    def test_failed_publish_does_not_leave_output(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "failed.img"
            with patch.object(replay.os, "fsync", side_effect=OSError("simulated I/O error")):
                with self.assertRaises(OSError):
                    replay.write_image(target, clean_image(), [])
            self.assertEqual(list(target.parent.iterdir()), [])


class DeviceTests(unittest.TestCase):
    def test_stock_cli_selects_hardware_verified_layout_for_appver(self):
        image = clean_image()
        package = bytes(replay.FIRMWARE_SIZE)
        for version, start in (("1.28", 40), ("1.31", 52)):
            argv = ["geeboon_flash.py", "--write", "--installed-version", version, "stock.bin"]
            with (
                self.subTest(version=version),
                patch.object(sys, "argv", argv),
                patch.object(flash, "read_regular", return_value=package),
                patch.object(flash, "digest", return_value=replay.REFERENCE_SHA256),
                patch.object(flash, "identify", return_value=(("disk9", 1), {})),
                patch.object(flash, "check_mounted"),
                patch.object(flash, "open_media", return_value=123),
                patch.object(flash, "snapshot", return_value=image),
                patch.object(flash.os, "close"),
                patch.object(flash, "flash") as writer,
                contextlib.redirect_stdout(io.StringIO()),
            ):
                flash.main()
                writer.assert_called_once()
                self.assertEqual(writer.call_args.args[2][4][0], start)

    def test_media_replacement_stops_before_opening(self):
        with (
            patch.object(flash, "command"),
            patch.object(flash, "identify", return_value=(("disk9", 2), {})),
            patch.object(flash, "open_media") as open_media,
        ):
            with self.assertRaisesRegex(ValueError, "identity or mount state changed"):
                flash.flash(("disk9", 1), clean_image(), [])
            open_media.assert_not_called()

    def test_short_write_is_not_retried(self):
        identity = ("disk9", 1)
        image = clean_image()
        plan = [(28, bytes(replay.SECTOR)), (29, bytes(replay.SECTOR))]
        with (
            patch.object(flash, "command"),
            patch.object(flash, "identify", return_value=(identity, {})),
            patch.object(flash, "open_media", return_value=123),
            patch.object(flash, "snapshot", return_value=image),
            patch.object(flash.os, "close"),
            patch.object(flash.os, "pwrite", return_value=1, create=True) as writer,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            with self.assertRaisesRegex(ValueError, "short write 1"):
                flash.flash(identity, image, plan)
            writer.assert_called_once()


if __name__ == "__main__":
    unittest.main()
