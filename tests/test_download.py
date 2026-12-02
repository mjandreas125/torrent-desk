import os
import tempfile
import time
import unittest
from pathlib import Path

from torrent_engine import Engine, Settings, lt


LOCAL_NETWORK = {
    "listen_interfaces": "127.0.0.1:0",
    "enable_dht": False,
    "enable_lsd": False,
    "enable_upnp": False,
    "enable_natpmp": False,
}


def fixture(root):
    source = root / "source"
    source.mkdir()
    payload = source / "test payload.bin"
    payload.write_bytes(os.urandom(2 * 1024 * 1024))
    storage = lt.file_storage()
    lt.add_files(storage, str(payload))
    creator = lt.create_torrent(storage, 16 * 1024, lt.create_torrent.v1_only)
    lt.set_piece_hashes(creator, str(source))
    torrent_path = root / "test payload.torrent"
    torrent_path.write_bytes(lt.bencode(creator.generate()))
    return payload, torrent_path


def start_seed(payload, torrent_path):
    seed = lt.session(LOCAL_NETWORK)
    params = lt.add_torrent_params()
    params.ti = lt.torrent_info(str(torrent_path))
    params.save_path = str(payload.parent)
    params.flags |= lt.torrent_flags.seed_mode
    params.flags &= ~(lt.torrent_flags.paused | lt.torrent_flags.auto_managed)
    seed.add_torrent(params)
    return seed


def wait_for_transfer(engine, torrent, seed):
    torrent.handle.connect_peer(("127.0.0.1", seed.listen_port()))
    deadline = time.monotonic() + 20
    while not torrent.handle.status().is_seeding and time.monotonic() < deadline:
        engine.tick()
        time.sleep(0.1)
    return torrent.handle.status().is_seeding


class DownloadTest(unittest.TestCase):
    def test_file_download_settings_and_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            payload, torrent_path = fixture(root)
            seed = start_seed(payload, torrent_path)
            data = root / "app"
            downloads = root / "chosen folder"
            engine = Engine(data, root / "default", LOCAL_NETWORK)
            self.assertEqual(engine.settings, Settings(str(root / "default")))
            engine.save_settings(Settings(str(downloads), 0, 0, True))
            torrent = engine.add(str(torrent_path))
            self.assertIs(torrent, engine.add(str(torrent_path)))
            self.assertFalse(torrent.handle.flags() & lt.torrent_flags.auto_managed)
            self.assertFalse(torrent.handle.flags() & lt.torrent_flags.paused)
            self.assertTrue(wait_for_transfer(engine, torrent, seed))
            engine.toggle_pause(torrent)
            engine.save_settings(Settings(str(root / "different folder"), 256, 64, False))
            engine.close()
            self.assertEqual(engine.errors, [])
            self.assertEqual(engine.completed, [torrent])
            self.assertTrue((downloads / payload.name).read_bytes() == payload.read_bytes())
            del engine

            restored = Engine(data, downloads, LOCAL_NETWORK)
            self.assertEqual(len(restored.torrents), 1)
            self.assertEqual(restored.settings, Settings(str(root / "different folder"), 256, 64, False))
            handle = restored.torrents[0].handle
            self.assertEqual(Path(handle.status().save_path), downloads)
            self.assertTrue(handle.flags() & lt.torrent_flags.paused)
            self.assertEqual(restored.session.get_settings()["download_rate_limit"], 256 * 1024)
            self.assertEqual(restored.session.get_settings()["upload_rate_limit"], 64 * 1024)
            self.assertEqual(restored.completed, [])
            restored.toggle_pause(restored.torrents[0])
            self.assertTrue(handle.flags() & lt.torrent_flags.auto_managed)
            restored.remove(restored.torrents[0])
            restored.close()
            self.assertEqual(list(restored.resume_dir.glob("*.resume")), [])
            self.assertTrue((downloads / payload.name).exists())
            del restored, seed

    def test_unresolved_magnet_restores_and_downloads(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            payload, torrent_path = fixture(root)
            magnet = lt.make_magnet_uri(lt.torrent_info(str(torrent_path)))
            engine = Engine(root / "app", root / "downloads", LOCAL_NETWORK)
            self.assertTrue(engine.add(magnet).resume_file.exists())
            engine.close()
            del engine
            restored = Engine(root / "app", root / "downloads", LOCAL_NETWORK)
            self.assertEqual(len(restored.torrents), 1)
            self.assertEqual(restored.errors, [])
            self.assertFalse(restored.torrents[0].handle.status().has_metadata)
            seed = start_seed(payload, torrent_path)
            self.assertTrue(wait_for_transfer(restored, restored.torrents[0], seed))
            restored.close()
            self.assertTrue((root / "downloads" / payload.name).read_bytes() == payload.read_bytes())
            del restored, seed


if __name__ == "__main__":
    unittest.main()
