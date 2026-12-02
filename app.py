import hashlib
import json
import os
import sys
import time
from pathlib import Path

from PySide6.QtCore import QLockFile, QStandardPaths, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QKeySequence, QShortcut
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QDialog,
    QFileDialog, QFormLayout, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMainWindow, QMenu, QProgressBar,
    QSpinBox, QStackedWidget, QSystemTrayIcon, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from glass import Canvas, Glass, GlassDialog, NAME, TitleStrip, button, chrome_button, configure_application, label
from torrent_engine import Engine, Settings, is_torrent_source, lt


def rate(value):
    if not value:
        return "—"
    if value < 1024:
        return f"{value} B/s"
    if value < 1024 * 1024:
        return f"{value / 1024:.1f} KiB/s"
    return f"{value / (1024 * 1024):.1f} MiB/s"


def existing_folder(path):
    while not path.is_dir() and path != path.parent:
        path = path.parent
    return path


def pick_files(parent, title, mode, start):
    host = GlassDialog(title, parent, minimum_width=620)
    picker = QFileDialog(host)
    picker.setOption(QFileDialog.Option.DontUseNativeDialog)
    picker.setParent(host, Qt.WindowType.Widget)
    picker.setObjectName("filePicker")
    picker.setFileMode(mode)
    start_path = Path(start).expanduser()
    picker.setDirectory(str(existing_folder(start_path)) if start_path.is_absolute() else str(Path.home()))
    if mode == QFileDialog.FileMode.Directory:
        picker.setOption(QFileDialog.Option.ShowDirsOnly)
    else:
        picker.setNameFilter("Torrent files (*.torrent)")
    picker.accepted.connect(host.accept)
    picker.rejected.connect(host.reject)
    host.body.addWidget(picker)
    host.resize(705, 500)
    return picker.selectedFiles() if host.exec() == QDialog.DialogCode.Accepted else []


def default_apps():
    if not QDesktopServices.openUrl(QUrl("ms-settings:defaultapps?registeredAppUser=Torrent%20Desk")):
        QDesktopServices.openUrl(QUrl("ms-settings:defaultapps"))


def message(parent, title, content, confirm=False):
    dialog = GlassDialog(title, parent)
    note = label(content)
    note.setWordWrap(True)
    dialog.body.addWidget(note)
    controls = QHBoxLayout()
    controls.addStretch()
    if confirm:
        controls.addWidget(button("Cancel", dialog.reject))
    controls.addWidget(button("Remove" if confirm else "OK", dialog.accept, True))
    dialog.body.addLayout(controls)
    return dialog.exec() == QDialog.DialogCode.Accepted


class Preferences(GlassDialog):
    def __init__(self, engine, parent, setup=False):
        super().__init__("First launch" if setup else "Settings", parent, minimum_width=590)
        self.engine = engine
        settings = engine.settings
        if setup:
            self.body.addWidget(label("Where should downloads go?", "setupTitle"))
            intro = label("Torrent Desk keeps downloading in the background when you close the window. "
                          "It starts transfers immediately with Force Start and unlimited speeds, "
                          "then sends a Windows notification when each download finishes.", "muted")
            intro.setWordWrap(True)
            self.body.addWidget(intro)
        layout = QFormLayout()
        layout.setVerticalSpacing(12)
        self.body.addLayout(layout)
        self.folder = QLineEdit(settings.folder)
        self.folder.setAccessibleName("Download folder")
        folder_row = QHBoxLayout()
        folder_row.addWidget(self.folder, 1)
        folder_row.addWidget(button("Browse…", self.browse))
        layout.addRow("Download folder", folder_row)
        self.download_limit = self.limit(settings.download_limit)
        self.upload_limit = self.limit(settings.upload_limit)
        layout.addRow("Download limit", self.download_limit)
        layout.addRow("Upload limit", self.upload_limit)
        self.force_start = QCheckBox("Force Start for new downloads")
        self.force_start.setToolTip("Start immediately, even when the download queue is full.")
        self.force_start.setChecked(settings.force_start)
        layout.addRow("", self.force_start)
        if not setup:
            layout.addRow("", label("Folder changes apply to new downloads.", "muted"))
        self.error = label("", "feedback")
        self.error.setWordWrap(True)
        self.error.hide()
        self.body.addWidget(self.error)
        controls = QHBoxLayout()
        if sys.platform == "win32" and getattr(sys, "frozen", False):
            controls.addWidget(button("Choose Windows defaults", default_apps))
        controls.addStretch()
        if not setup:
            controls.addWidget(button("Cancel", self.reject))
        save = button("Start using Torrent Desk" if setup else "Save settings", self.save, True)
        save.setDefault(True)
        controls.addWidget(save)
        self.body.addLayout(controls)

    @staticmethod
    def limit(value):
        control = QSpinBox()
        control.setRange(0, 2_097_151)
        control.setSpecialValueText("Unlimited")
        control.setSuffix(" KiB/s")
        control.setValue(value)
        return control

    def browse(self):
        paths = pick_files(self, "Download folder", QFileDialog.FileMode.Directory, self.folder.text())
        if paths:
            self.folder.setText(str(Path(paths[0])))

    def save(self):
        try:
            self.engine.save_settings(Settings(
                self.folder.text().strip(), self.download_limit.value(), self.upload_limit.value(),
                self.force_start.isChecked(), setup_done=True,
            ))
        except (OSError, RuntimeError, ValueError) as error:
            self.error.setText(str(error))
            self.error.show()
            return
        self.accept()


class Window(QMainWindow):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        self.rows = []
        self.quitting = False
        self.setWindowTitle(NAME)
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint
                            | Qt.WindowType.WindowMinMaxButtonsHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(1070, 685)
        self.setMinimumSize(795, 460)
        self.setAcceptDrops(True)
        central = Canvas(resizable=True)
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(16, 16, 16, 15)
        outer.setSpacing(11)

        top = TitleStrip(central, tint=142)
        toolbar = QHBoxLayout(top)
        toolbar.setContentsMargins(16, 10, 10, 10)
        toolbar.setSpacing(9)
        logo = QLabel()
        logo.setPixmap(self.windowIcon().pixmap(32, 32))
        logo.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        toolbar.addWidget(logo)
        title_widget = label(NAME, "title")
        title_widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        toolbar.addWidget(title_widget)
        toolbar.addStretch()
        toolbar.addWidget(button("Add torrent…", self.choose, True))
        toolbar.addWidget(button("Paste magnet", self.paste))
        toolbar.addWidget(button("Settings", self.preferences))
        toolbar.addSpacing(5)
        toolbar.addWidget(chrome_button("−", "Minimize", self.showMinimized))
        self.maximize_button = chrome_button("□", "Maximize", self.toggle_maximize)
        toolbar.addWidget(self.maximize_button)
        toolbar.addWidget(chrome_button("×", "Close to tray", self.close, True))
        outer.addWidget(top)

        panel = Glass(central, radius=23, tint=123, texture=0.59)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(12, 12, 12, 11)
        panel_layout.setSpacing(10)
        actions = QHBoxLayout()
        actions.setContentsMargins(4, 0, 4, 0)
        self.pause_button = button("Pause", self.toggle_pause)
        self.open_button = button("Open folder", self.open_folder)
        self.remove_button = button("Remove", self.remove)
        for action in (self.pause_button, self.open_button, self.remove_button):
            actions.addWidget(action)
        actions.addStretch()
        self.count = label("", "muted")
        actions.addWidget(self.count)
        panel_layout.addLayout(actions)

        self.stack = QStackedWidget()
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(("Name", "Progress", "Status", "Down", "Up", "Seeds", "Peers"))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(42)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column, width in enumerate((125, 120, 84, 84, 54, 54), start=1):
            header.resizeSection(column, width)
        self.table.itemSelectionChanged.connect(self.update_actions)
        self.table.cellDoubleClicked.connect(lambda *_: self.open_folder())
        self.stack.addWidget(self.table)

        empty = QWidget()
        empty_layout = QVBoxLayout(empty)
        empty_layout.addStretch()
        card = Glass(central, radius=23, tint=151)
        card.setFixedWidth(390)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(23, 24, 23, 22)
        card_layout.setSpacing(8)
        large_logo = QLabel()
        large_logo.setPixmap(self.windowIcon().pixmap(52, 52))
        large_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(large_logo)
        for text, style in (
            ("No downloads yet", "emptyTitle"),
            ("Drop a .torrent file here or paste a magnet link.", "muted"),
        ):
            widget = label(text, style)
            widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
            card_layout.addWidget(widget)
        empty_layout.addWidget(card, alignment=Qt.AlignmentFlag.AlignHCenter)
        empty_layout.addStretch()
        self.stack.addWidget(empty)
        self.stack.setCurrentWidget(empty)
        panel_layout.addWidget(self.stack, 1)
        outer.addWidget(panel, 1)

        footer_panel = Glass(central, radius=14, tint=154)
        footer = QHBoxLayout(footer_panel)
        footer.setContentsMargins(13, 6, 13, 6)
        self.feedback = label("", "feedback")
        self.destination = label("", "muted")
        self.destination.setMinimumWidth(0)
        footer.addWidget(self.destination, 1)
        footer.addWidget(self.feedback, 1)
        self.feedback.hide()
        self.speeds = label("", "muted")
        footer.addWidget(self.speeds)
        outer.addWidget(footer_panel)

        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        self.tray.setToolTip(NAME)
        tray_menu = QMenu(self)
        tray_menu.addAction("Open Torrent Desk", self.restore_window)
        tray_menu.addAction("Quit", self.quit)
        self.tray.setContextMenu(tray_menu)
        self.tray.activated.connect(self.tray_activated)
        self.tray.messageClicked.connect(self.restore_window)
        if self.tray.isSystemTrayAvailable():
            self.tray.show()

        for key, action in (("Ctrl+O", self.choose), ("Ctrl+V", self.paste), ("Ctrl+,", self.preferences),
                            ("Ctrl+Q", self.quit)):
            QShortcut(QKeySequence(key), self).activated.connect(action)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(750)
        self.refresh()

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def changeEvent(self, event):
        super().changeEvent(event)
        if hasattr(self, "maximize_button"):
            self.maximize_button.setText("❐" if self.isMaximized() else "□")
            self.maximize_button.setToolTip("Restore" if self.isMaximized() else "Maximize")

    def closeEvent(self, event):
        if not self.quitting and self.tray.isVisible():
            self.hide()
            event.ignore()
        else:
            event.accept()

    def quit(self):
        self.quitting = True
        self.tray.hide()
        QApplication.quit()

    def restore_window(self):
        if self.isMinimized():
            self.showNormal()
        else:
            self.show()
        self.raise_()
        self.activateWindow()

    def tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.restore_window()

    def selected(self):
        row = self.table.currentRow()
        return self.rows[row] if self.table.selectionModel().hasSelection() and row >= 0 else None

    def update_actions(self):
        torrent = self.selected()
        for action in (self.pause_button, self.open_button, self.remove_button):
            action.setEnabled(torrent is not None)
        paused = torrent and torrent.handle.flags() & lt.torrent_flags.paused
        self.pause_button.setText("Resume" if paused else "Pause")

    def sync_rows(self):
        if self.rows == self.engine.torrents:
            return
        selected = self.selected()
        self.table.clearSelection()
        self.rows = list(self.engine.torrents)
        self.table.setRowCount(len(self.rows))
        for row in range(len(self.rows)):
            for column in (0, 2, 3, 4, 5, 6):
                if self.table.item(row, column) is None:
                    item = QTableWidgetItem()
                    if column >= 3:
                        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    self.table.setItem(row, column, item)
            if self.table.cellWidget(row, 1) is None:
                progress = QProgressBar()
                progress.setRange(0, 1000)
                progress.setTextVisible(False)
                progress.setFixedHeight(7)
                percent = label("", "muted")
                percent.setFixedWidth(40)
                percent.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                cell = QWidget()
                cell.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                row_layout = QHBoxLayout(cell)
                row_layout.setContentsMargins(8, 0, 6, 0)
                row_layout.addWidget(progress, 1)
                row_layout.addWidget(percent)
                self.table.setCellWidget(row, 1, cell)
        if selected in self.rows:
            self.table.selectRow(self.rows.index(selected))
        self.stack.setCurrentIndex(0 if self.rows else 1)

    def refresh(self):
        self.engine.tick()
        self.sync_rows()
        total_down = total_up = 0
        for row, torrent in enumerate(self.rows):
            status = torrent.handle.status()
            paused = status.flags & lt.torrent_flags.paused
            if torrent.error:
                state = "Error"
            elif paused:
                state = "Queued" if status.flags & lt.torrent_flags.auto_managed else "Paused"
            else:
                state = {
                    lt.torrent_status.checking_files: "Checking",
                    lt.torrent_status.downloading_metadata: "Finding peers",
                    lt.torrent_status.downloading: "Downloading",
                    lt.torrent_status.finished: "Finished",
                    lt.torrent_status.seeding: "Seeding",
                    lt.torrent_status.checking_resume_data: "Checking",
                }.get(status.state, "Starting")
            values = (
                status.name or torrent.resume_file.stem, state, rate(status.download_payload_rate),
                rate(status.upload_payload_rate), str(status.num_seeds), str(max(0, status.num_peers - status.num_seeds)),
            )
            for column, value in zip((0, 2, 3, 4, 5, 6), values):
                self.table.item(row, column).setText(value)
            self.table.item(row, 0).setToolTip(values[0])
            self.table.item(row, 2).setToolTip(torrent.error or ("Force Start" if not paused and not status.flags & lt.torrent_flags.auto_managed else state))
            self.table.item(row, 5).setToolTip("Connected seeders")
            self.table.item(row, 6).setToolTip("Connected peers who are not seeding")
            progress = self.table.cellWidget(row, 1).layout()
            progress.itemAt(0).widget().setValue(round(status.progress * 1000))
            progress.itemAt(1).widget().setText(f"{status.progress:.0%}")
            total_down += status.download_payload_rate
            total_up += status.upload_payload_rate
        self.count.setText(f"{len(self.rows)} torrent" + ("" if len(self.rows) == 1 else "s"))
        self.speeds.setText(f"↓ {rate(total_down)}    ↑ {rate(total_up)}")
        folder = self.engine.settings.folder
        self.destination.setToolTip(folder)
        width = max(120, self.destination.width())
        self.destination.setText(self.destination.fontMetrics().elidedText(folder, Qt.TextElideMode.ElideMiddle, width))
        for torrent in self.engine.completed:
            self.tray.showMessage("Download complete", torrent.handle.status().name or torrent.resume_file.stem,
                                  self.windowIcon())
        self.engine.completed.clear()
        self.update_actions()
        if self.engine.errors:
            self.show_error(self.engine.errors[-1])
            self.engine.errors.clear()

    def show_error(self, message):
        self.feedback.setToolTip(message)
        self.feedback.setText(message if len(message) <= 95 else message[:92] + "…")
        self.feedback.setVisible(bool(message))
        self.destination.setVisible(not message)

    def add_sources(self, sources):
        errors = []
        added = None
        for source in sources:
            try:
                added = self.engine.add(source)
            except (OSError, RuntimeError, ValueError) as error:
                errors.append(str(error))
        self.refresh()
        if added is not None:
            self.table.selectRow(self.rows.index(added))
            self.show_error("")
        if errors:
            self.show_error(errors[-1])

    def choose(self):
        paths = pick_files(self, "Add torrents", QFileDialog.FileMode.ExistingFiles, str(Path.home()))
        if paths:
            self.add_sources(paths)

    def paste(self):
        clipboard = QApplication.clipboard().text().strip()
        initial = clipboard if clipboard.lower().startswith("magnet:") else ""
        dialog = GlassDialog("Add magnet link", self, minimum_width=545)
        field = QLineEdit(initial)
        field.setPlaceholderText("magnet:?xt=…")
        field.setAccessibleName("Magnet link")
        dialog.body.addWidget(field)
        controls = QHBoxLayout()
        controls.addStretch()
        controls.addWidget(button("Cancel", dialog.reject))
        add = button("Start download", dialog.accept, True)
        add.setDefault(True)
        add.setEnabled(initial.lower().startswith("magnet:"))
        field.textChanged.connect(lambda text: add.setEnabled(text.strip().lower().startswith("magnet:")))
        controls.addWidget(add)
        dialog.body.addLayout(controls)
        field.setFocus()
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.add_sources([field.text().strip()])

    def preferences(self):
        Preferences(self.engine, self).exec()

    def toggle_pause(self):
        torrent = self.selected()
        if torrent:
            self.engine.toggle_pause(torrent)
            self.refresh()

    def open_folder(self):
        torrent = self.selected()
        if torrent:
            folder = existing_folder(Path(torrent.handle.status().save_path))
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def remove(self):
        torrent = self.selected()
        if not torrent:
            return
        if message(self, "Remove torrent", "Remove this torrent from the list? Downloaded files will stay on disk.", confirm=True):
            try:
                self.engine.remove(torrent)
            except OSError as error:
                self.show_error(str(error))
            self.refresh()

    @staticmethod
    def dropped_sources(event):
        mime = event.mimeData()
        if mime.hasUrls():
            return [
                url.toLocalFile() if url.isLocalFile() else url.toString()
                for url in mime.urls()
                if is_torrent_source(url.toLocalFile() if url.isLocalFile() else url.toString())
            ]
        text = mime.text().strip()
        return [text] if text.lower().startswith("magnet:") else []

    def dragEnterEvent(self, event):
        if self.dropped_sources(event):
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.add_sources(self.dropped_sources(event))
        event.acceptProposedAction()


class OpenRequests:
    def __init__(self, data_dir):
        self.lock = QLockFile(str(data_dir / "instance.lock"))
        self.name = "TorrentDesk-" + hashlib.sha256(os.fsencode(data_dir)).hexdigest()[:20]
        self.server = QLocalServer()
        self.receive = None

    def start(self, sources):
        if self.lock.tryLock(0):
            QLocalServer.removeServer(self.name)
            self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
            if not self.server.listen(self.name):
                raise RuntimeError(self.server.errorString())
            self.server.newConnection.connect(self.accept)
            return True
        client = QLocalSocket()
        for _ in range(25):
            client.abort()
            client.connectToServer(self.name)
            if client.waitForConnected(150):
                message = json.dumps(sources).encode("utf-8") + b"\n"
                if client.write(message) == len(message):
                    if client.bytesToWrite() == 0 or client.waitForBytesWritten(1000):
                        client.disconnectFromServer()
                        return False
                break
            time.sleep(0.08)
        raise RuntimeError("The running instance isn't ready. Try opening the file again.")

    def accept(self):
        while self.server.hasPendingConnections():
            client = self.server.nextPendingConnection()
            client.readyRead.connect(lambda client=client: self.read(client))
            client.disconnected.connect(client.deleteLater)
            self.read(client)

    def read(self, client):
        if not client.canReadLine():
            return
        try:
            sources = json.loads(bytes(client.readLine()))
        except (UnicodeError, ValueError):
            return
        if isinstance(sources, list) and all(isinstance(source, str) and is_torrent_source(source) for source in sources):
            self.receive(sources)


def main():
    app = QApplication([sys.argv[0]])
    configure_application(app)
    data_dir = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
    downloads = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation))
    sources = [arg if arg.lower().startswith("magnet:") else str(Path(arg).absolute())
               for arg in sys.argv[1:] if is_torrent_source(arg)]
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        requests = OpenRequests(data_dir)
        if not requests.start(sources):
            return 0
        engine = Engine(data_dir, downloads)
        window = Window(engine)
    except (OSError, RuntimeError, ValueError) as error:
        message(None, "Could not start Torrent Desk", str(error))
        return 1

    pending = list(sources)

    def receive(paths):
        if not engine.settings.setup_done:
            pending.extend(paths)
            dialog = app.activeModalWidget()
            if dialog:
                dialog.raise_()
                dialog.activateWindow()
            return
        window.restore_window()
        if paths:
            window.add_sources(paths)

    def finish_setup():
        if not engine.settings.setup_done:
            dialog = Preferences(engine, window, setup=True)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                window.quit()
                return
        if pending:
            window.add_sources(pending)
            pending.clear()

    requests.receive = receive
    app.aboutToQuit.connect(engine.close)
    window.show()
    QTimer.singleShot(0, finish_setup)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
