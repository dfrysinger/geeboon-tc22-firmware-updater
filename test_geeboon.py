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

    def test_theme_plan_replays_the_captured_transfer_at_131_size(self):
        package = bytes(range(256)) * ((replay.FIRMWARE_SIZE + 2048) // 256)
        data_writes = replay.SEQUENCE[4:10] + ((244, 20480),)
        padded = package.ljust(sum(length for _, length in data_writes), b"\0")
        captured = (layout.GBN_METADATA[:4]
                    + [(lba, padded[(lba - 52) * replay.SECTOR:(lba - 52) * replay.SECTOR + length])
                       for lba, length in data_writes]
                    + layout.GBN_METADATA[-2:])
        self.assertEqual(flash.theme_plan(package), [(lba, bytes(data)) for lba, data in captured])

    def test_theme_plan_resizes_for_smaller_builds(self):
        package = bytes(371200)  # a theme built on a 369,152-byte firmware
        plan = flash.theme_plan(package)
        self.assertEqual([lba for lba, _ in plan][4:-2], [52, 84, 116, 148, 180, 212])
        fat = plan[2][1]
        chain = [replay.fat12_entry(fat, cluster) for cluster in range(6, 57)]
        self.assertEqual(chain[:45], list(range(7, 52)))
        self.assertEqual(chain[45], 0xFFF)
        self.assertEqual(set(chain[46:]), {0})
        entry = next(i for i in range(0, 4096, 32) if plan[1][1][i:i + 11] == flash.THEME_ENTRY)
        self.assertEqual(struct.unpack_from("<I", plan[1][1], entry + 28)[0], len(package))
        with self.assertRaisesRegex(ValueError, "at most 417,792"):
            flash.theme_plan(bytes(417793))

    def test_theme_cli_needs_no_appver_only_a_recognized_model(self):
        image = clean_image()
        for version, ok in (("1.22", True), (None, False)):
            argv = ["geeboon_flash.py", "--write", "theme.gbn"]
            with (
                self.subTest(version=version),
                patch.object(sys, "argv", argv),
                patch.object(flash, "read_regular", return_value=bytes(371200)),
                patch.object(flash, "parse_base", return_value=(bytes(369152), version)),
                patch("geeboon_preview.verify_layout", side_effect=ValueError("found 0 candidates")),
                patch.object(flash, "identify", return_value=(("disk9", 1), {})),
                patch.object(flash, "check_mounted"),
                patch.object(flash, "open_media", return_value=123),
                patch.object(flash, "snapshot", return_value=image),
                patch.object(flash.os, "close"),
                patch.object(flash, "flash") as writer,
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                if ok:
                    flash.main()
                    self.assertEqual(writer.call_args.args[2][4][0], 52)
                else:
                    with self.assertRaises(SystemExit):
                        flash.main()
                    writer.assert_not_called()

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


def make_zip(files):
    import zipfile

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


class DropTests(unittest.TestCase):
    """The editor accepts Geeboon's download zip as well as the bare firmware."""

    def setUp(self):
        global editor
        try:
            import geeboon_editor as editor
        except ImportError as error:  # unicorn missing on this interpreter
            self.skipTest(str(error))

    def test_a_bare_file_passes_through(self):
        self.assertEqual(editor.unpack_firmware(b"\x00" * 16, "a.bin"), (b"\x00" * 16, "a.bin"))

    def test_the_download_zip_yields_its_bin(self):
        firmware = b"\x01" * 4096
        data = make_zip({
            "HC24_TC22_1.31.txt": b"release notes",
            "__MACOSX/._HC24_TC22_1.31RELEASE_MAINLANG.bin": b"resource fork",
            "HC24_TC22_1.31RELEASE_MAINLANG.bin": firmware,
        })
        self.assertEqual(
            editor.unpack_firmware(data, "HC24_TC22_1.31.zip"),
            (firmware, "HC24_TC22_1.31RELEASE_MAINLANG.bin"),
        )

    def test_a_zip_without_firmware_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no TC22/HC24 firmware inside"):
            editor.unpack_firmware(make_zip({"notes.txt": b"hi"}), "x.zip")

    def test_a_zip_with_two_firmware_files_keeps_the_one_that_loads(self):
        data = make_zip({"good.bin": b"good", "junk.bin": b"junk"})

        def fake_load(content, name):
            if content != b"good":
                raise ValueError("not firmware")
            return content, "1.31"

        with patch.object(editor, "load_package", fake_load):
            self.assertEqual(editor.unpack_firmware(data, "x.zip"), (b"good", "good.bin"))
            with self.assertRaisesRegex(ValueError, "more than one firmware"):
                editor.unpack_firmware(make_zip({"a.bin": b"good", "b.gbn": b"good"}), "x.zip")

    def test_oversized_members_are_skipped(self):
        data = make_zip({"huge.bin": b"\x00" * (editor.MAX_FIRMWARE + 1)})
        with self.assertRaisesRegex(ValueError, "no TC22/HC24 firmware inside"):
            editor.unpack_firmware(data, "x.zip")

    def test_a_broken_zip_is_refused(self):
        with self.assertRaisesRegex(ValueError, "not a readable zip"):
            editor.unpack_firmware(b"PK\x03\x04garbage", "x.zip")


if __name__ == "__main__":
    unittest.main()
