import json
import os
import time
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import libtorrent as lt


@dataclass(frozen=True)
class Settings:
    folder: str
    download_limit: int = 0
    upload_limit: int = 0
    force_start: bool = True
    setup_done: bool = False


def atomic_write(path, data):
    scratch = path.with_suffix(path.suffix + ".tmp")
    scratch.write_bytes(data)
    os.replace(scratch, path)


def load_settings(path, downloads):
    if path.exists():
        return Settings(**json.loads(path.read_text(encoding="utf-8")))
    return Settings(str(downloads))


def is_torrent_source(source):
    return source.lower().startswith("magnet:") or Path(source).suffix.lower() == ".torrent"


@dataclass
class Torrent:
    handle: object
    resume_file: Path
    error: str = ""
    resume_pending: int = 0
    finished: bool = False
    notify_on_save: bool = False


class Engine:
    def __init__(self, data_dir, downloads, session_options=None):
        self.data_dir = data_dir
        self.resume_dir = data_dir / "torrents"
        self.resume_dir.mkdir(parents=True, exist_ok=True)
        self.settings_path = data_dir / "settings.json"
        self.settings = load_settings(self.settings_path, downloads)
        self.session = lt.session({
            "user_agent": "TorrentDesk/0.2.1",
            "listen_interfaces": "0.0.0.0:0,[::]:0",
            "alert_mask": int(lt.alert.category_t.error_notification | lt.alert.category_t.storage_notification
                              | lt.alert.category_t.status_notification),
            **(session_options or {}),
        })
        self.torrents = []
        self.errors = []
        self.completed = []
        self.last_save = time.monotonic()
        self.apply_limits()
        for path in sorted(self.resume_dir.glob("*.resume")):
            try:
                params = lt.read_resume_data(path.read_bytes())
                finished = bool(params.have_pieces) and all(params.have_pieces)
                self.torrents.append(Torrent(self.session.add_torrent(params), path, finished=finished))
            except (OSError, RuntimeError) as error:
                self.errors.append(f"Could not restore {path.name}: {error}")

    def apply_limits(self):
        self.session.apply_settings({
            "download_rate_limit": self.settings.download_limit * 1024,
            "upload_rate_limit": self.settings.upload_limit * 1024,
        })

    def save_settings(self, settings):
        path = Path(settings.folder).expanduser()
        if not path.is_absolute():
            raise ValueError("Choose an absolute path for the download folder.")
        path.mkdir(parents=True, exist_ok=True)
        settings = replace(settings, folder=str(path))
        atomic_write(self.settings_path, json.dumps(asdict(settings), indent=2).encode("utf-8"))
        self.settings = settings
        self.apply_limits()

    def add(self, source):
        if source.lower().startswith("magnet:"):
            params = lt.parse_magnet_uri(source)
            hashes = params.info_hashes
        elif Path(source).suffix.lower() == ".torrent":
            params = lt.add_torrent_params()
            params.ti = lt.torrent_info(source)
            hashes = params.ti.info_hashes()
        else:
            raise ValueError("Choose a .torrent file or paste a magnet link.")
        for torrent in self.torrents:
            existing = torrent.handle.info_hashes()
            if ((hashes.has_v1() and existing.has_v1() and hashes.v1 == existing.v1)
                    or (hashes.has_v2() and existing.has_v2() and hashes.v2 == existing.v2)):
                return torrent

        folder = Path(self.settings.folder)
        folder.mkdir(parents=True, exist_ok=True)
        params.save_path = str(folder)
        params.flags &= ~lt.torrent_flags.paused
        if self.settings.force_start:
            params.flags &= ~lt.torrent_flags.auto_managed
        else:
            params.flags |= lt.torrent_flags.auto_managed
        identity = str(hashes.v1 if hashes.has_v1() else hashes.v2)
        path = self.resume_dir / f"{identity}.resume"
        handle = self.session.add_torrent(params)
        try:
            atomic_write(path, lt.write_resume_data_buf(params))
        except (OSError, RuntimeError):
            self.session.remove_torrent(handle)
            raise
        torrent = Torrent(handle, path)
        self.torrents.append(torrent)
        self.request_resume(torrent)
        return torrent

    @staticmethod
    def request_resume(torrent, flush=False):
        flags = lt.save_resume_flags_t.save_info_dict
        if flush:
            flags |= lt.save_resume_flags_t.flush_disk_cache
        torrent.handle.save_resume_data(flags)
        torrent.resume_pending += 1

    def toggle_pause(self, torrent):
        handle = torrent.handle
        if handle.flags() & lt.torrent_flags.paused:
            if self.settings.force_start:
                handle.unset_flags(lt.torrent_flags.auto_managed)
            else:
                handle.set_flags(lt.torrent_flags.auto_managed)
            torrent.error = ""
            handle.clear_error()
            handle.unset_flags(lt.torrent_flags.upload_mode)
            handle.resume()
        else:
            handle.unset_flags(lt.torrent_flags.auto_managed)
            handle.pause()
        self.request_resume(torrent)

    def remove(self, torrent):
        torrent.resume_file.unlink(missing_ok=True)
        self.session.remove_torrent(torrent.handle)
        self.torrents.remove(torrent)

    def process_alerts(self):
        for alert in self.session.pop_alerts():
            if not isinstance(alert, (lt.save_resume_data_alert, lt.save_resume_data_failed_alert,
                                      lt.torrent_finished_alert, lt.torrent_error_alert, lt.file_error_alert)):
                continue
            torrent = next((entry for entry in self.torrents if entry.handle == alert.handle), None)
            if torrent is None:
                continue
            if isinstance(alert, lt.save_resume_data_alert):
                torrent.resume_pending -= 1
                try:
                    atomic_write(torrent.resume_file, lt.write_resume_data_buf(alert.params))
                    if torrent.notify_on_save and not torrent.resume_pending:
                        self.completed.append(torrent)
                        torrent.notify_on_save = False
                except (OSError, RuntimeError) as error:
                    self.errors.append(f"Could not save progress: {error}")
            elif isinstance(alert, lt.save_resume_data_failed_alert):
                torrent.resume_pending -= 1
                self.errors.append(f"Could not save progress: {alert.error.message()}")
            elif isinstance(alert, lt.torrent_finished_alert):
                if not torrent.finished:
                    torrent.finished = True
                    torrent.notify_on_save = True
                    self.request_resume(torrent, flush=True)
            else:
                torrent.error = alert.error.message()

    def tick(self):
        self.process_alerts()
        if time.monotonic() - self.last_save >= 15:
            for torrent in self.torrents:
                if not torrent.resume_pending and torrent.handle.status().need_save_resume:
                    self.request_resume(torrent)
            self.last_save = time.monotonic()

    def close(self):
        self.process_alerts()
        for torrent in self.torrents:
            self.request_resume(torrent, flush=True)
        deadline = time.monotonic() + 5
        while any(torrent.resume_pending for torrent in self.torrents) and time.monotonic() < deadline:
            self.session.wait_for_alert(100)
            self.process_alerts()
        if any(torrent.resume_pending for torrent in self.torrents):
            self.errors.append("Some downloads could not save their latest progress.")
