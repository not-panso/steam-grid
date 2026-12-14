"""
Install Grid
============
A small PyQt6 GUI that downloads a pre-built Steam library grid (a zip archive)
and extracts it directly into the user's Steam `userdata` folder, so custom
grid artwork shows up in Steam for the selected user/account.

Flow:
    1. Welcome page -> pick OS-specific install page.
    2. User confirms (or browses to) their `Steam/userdata` folder.
    3. A background `Worker` downloads `main.zip`, extracts it safely
       (preventing zip-slip), deletes the archive, and reports progress.

Tested on Windows and Linux.
"""

# --- Standard library imports ---------------------------------------------
import os, sys, urllib.request, zipfile, shutil, platform

# --- PyQt6 imports --------------------------------------------------------
from PyQt6.QtCore import Qt, QObject, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QStackedWidget, QWidget, QLabel,
    QPushButton, QVBoxLayout, QHBoxLayout, QLineEdit, QTextEdit, QFileDialog,
)

# --- Constants ------------------------------------------------------------
# Direct download URL for the Steam grid archive hosted by the author.
directdl = 'https://file.panso.win/main.zip'
# Local filename used while the zip is staged on disk before extraction.
output = 'main.zip'
# Cached OS detection so we only call platform.system() once.
system = platform.system()


class Worker(QObject):
    """
    Background worker that performs the heavy I/O (download + extract) off
    the GUI thread so the UI stays responsive.

    Signals:
        progress (str): Emitted with a human-readable status / log line.
        finished ():    Emitted exactly once when the run completes
                        (success or failure) so the thread can shut down.
    """

    # Qt signal: carries a string status message for the log box.
    progress = pyqtSignal(str)
    # Qt signal: no payload, just a "we're done" notification.
    finished = pyqtSignal()

    def __init__(self, inputed_path):
        super().__init__()
        # Absolute (or relative) path the user chose for the Steam userdata folder.
        self.inputed_path = inputed_path

    def run(self):
        """Download the grid zip, extract it into the target folder, then clean up."""
        # Warn the user not to close the app mid-install.
        self.progress.emit("Do not close the app!\n")
        try:
            # Resolve and normalise the target directory:
            #   strip whitespace and any surrounding double-quotes (drag-and-drop
            #   on Windows often includes quotes), then make it absolute.
            target_dir = os.path.abspath(self.inputed_path.strip().strip('"'))
            if not os.path.isdir(target_dir):
                self.progress.emit(f"Error: Folder not found: '{target_dir}'")
                return

            # Path of the zip we'll write into the target folder before extraction.
            zip_path = os.path.join(target_dir, output)

            # --- Download -----------------------------------------------------
            self.progress.emit("Downloading grid...")
            # Build a request with a normal browser User-Agent; some hosts refuse
            # the default urllib/3.x User-Agent.
            req = urllib.request.Request(
                directdl,
                headers={"User-Agent": "Mozilla/5.0"}
            )
            # Stream the response straight to disk to avoid loading the whole
            # archive into memory.
            with urllib.request.urlopen(req, timeout=30) as response, open(zip_path, "wb") as out_file:
                shutil.copyfileobj(response, out_file)

            # --- Extract (with zip-slip protection) --------------------------
            self.progress.emit("Extracting files directly into target folder...")
            with zipfile.ZipFile(zip_path, "r") as zip_ref:
                for member in zip_ref.infolist():
                    # Skip directory entries -- we'll create dirs as needed below.
                    if member.is_dir():
                        continue

                    # Normalise the entry name: strip leading slashes, split into parts,
                    # and reject anything suspicious (empty parts, parent refs).
                    rel_parts = member.filename.lstrip("/").split("/")
                    if not rel_parts or any(p in ("", "..") for p in rel_parts):
                        continue

                    # Resolve the destination and confirm it's still inside target_dir
                    # to defend against zip-slip (entries like "../../etc/passwd").
                    dest_file = os.path.abspath(os.path.join(target_dir, *rel_parts))
                    if not dest_file.startswith(target_dir + os.sep):
                        continue

                    # Make sure the parent directory exists, then copy the file.
                    os.makedirs(os.path.dirname(dest_file), exist_ok=True)
                    with zip_ref.open(member, "r") as src, open(dest_file, "wb") as dst:
                        shutil.copyfileobj(src, dst)

            # --- Cleanup ------------------------------------------------------
            self.progress.emit("Deleting temporary ZIP file...")
            if os.path.exists(zip_path):
                os.remove(zip_path)

            self.progress.emit("\nAll done!")

        except Exception as e:
            # Catch *any* failure (network, permissions, bad zip, etc.) and
            # surface it to the log instead of crashing the GUI.
            self.progress.emit(f"\nAN ERROR OCCURRED: {e}")
        finally:
            # Always notify the GUI thread that the worker is done so it can
            # clean up the QThread regardless of success/failure.
            self.finished.emit()


class MainWindow(QMainWindow):
    """
    Top-level window. Holds a QStackedWidget that swaps between:
        - the welcome page
        - the Windows install page
        - the Linux install page
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle('Install Steam Grid')

        # The stacked widget lets us switch between pages cleanly.
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        # Build the three pages once and reuse them.
        self.welcome_widget = self.weclome_page()
        self.win_page = self.install_win()
        self.linux_page = self.install_linux()

        # addWidget order = page index (0, 1, 2).
        self.stack.addWidget(self.welcome_widget)
        self.stack.addWidget(self.win_page)
        self.stack.addWidget(self.linux_page)

    def weclome_page(self):
        """Intro screen with a Continue button that routes to the right OS page."""
        page = QWidget()
        layout = QVBoxLayout()

        # Short explanation of what the tool does.
        welcome_txt = QLabel('This application will install a Steam grid for your games for the account you select.')
        welcome_txt.setWordWrap(True)
        welcome_txt.setAlignment(Qt.AlignmentFlag.AlignCenter)

        continue_button = QPushButton('Continue')
        cancel_button = QPushButton('Cancel')
        # Cancel just closes the window/app.
        cancel_button.clicked.connect(self.close)

        def choose_os():
            """Route to the install page that matches the host OS."""
            if system == 'Windows':
                self.stack.setCurrentWidget(self.win_page)
            elif system == 'Linux':
                self.stack.setCurrentWidget(self.linux_page)
            # On any other OS we just stay on the welcome page.

        continue_button.clicked.connect(choose_os)

        layout.addWidget(welcome_txt)
        layout.addWidget(continue_button)
        layout.addWidget(cancel_button)
        page.setLayout(layout)

        return page

    def install_win(self):
        """Windows install page: default path + browse + start + log."""
        page = QWidget()
        vlayout = QVBoxLayout()
        hlayout = QHBoxLayout()

        # Instructions for the user.
        instructions = QLabel(
            'Now you have to select the Steam/userdata/(random numbers) folder directory on your pc\n'
            '(Default Steam userdata folder directory on your system is already in the text box)'
            )
        instructions.setWordWrap(True)
        instructions.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Pre-filled with the typical 64-bit Steam install path on Windows.
        path_input = QLineEdit(r'C:/Program Files (x86)/Steam/userdata')
        browse_button = QPushButton('Browse')
        start_button = QPushButton('Start')

        # Read-only log area showing worker progress messages.
        log_box = QTextEdit()
        log_box.setReadOnly(True)
        log_box.setPlaceholderText('Progress will be shown here...')

        vlayout.addWidget(instructions)
        hlayout.addWidget(path_input)
        hlayout.addWidget(browse_button)
        vlayout.addLayout(hlayout)
        vlayout.addWidget(start_button)
        vlayout.addWidget(log_box)
        page.setLayout(vlayout)

        def open_folder_dialog():
            """Open a native folder picker seeded with the current text/default."""
            start_dir = path_input.text().strip() or r'C:/Program Files (x86)/Steam/userdata'
            folder = QFileDialog.getExistingDirectory(page, 'Select Steam userdata Folder', start_dir)
            if folder:
                path_input.setText(folder)

        browse_button.clicked.connect(open_folder_dialog)

        def on_start_click():
            """Spin up the Worker on its own QThread and wire signals to the UI."""
            # Hide Start so the user can't kick off two installs at once.
            start_button.hide()
            inputed_path = path_input.text()
            log_box.clear()

            # Standard PyQt pattern: a QObject Worker living on a QThread.
            self.thread = QThread()
            self.worker = Worker(inputed_path)
            self.worker.moveToThread(self.thread)

            # Start the worker's run() when the thread starts.
            self.thread.started.connect(self.worker.run)
            # Forward progress strings to the log box (thread-safe via signals).
            self.worker.progress.connect(log_box.append)
            # Worker done -> stop the thread's event loop.
            self.worker.finished.connect(self.thread.quit)
            # Defer deletion of both objects until their respective threads idle,
            # avoiding "QObject: Cannot create children for a parent that is in a different thread" errors.
            self.worker.finished.connect(self.worker.deleteLater)
            self.thread.finished.connect(self.thread.deleteLater)

            def switch_to_close():
                """Once the worker is done, repurpose Start as a Close button."""
                start_button.setText('Close')
                try:
                    start_button.clicked.disconnect()
                except TypeError:
                    # Nothing was connected (shouldn't happen here, but be safe).
                    pass
                start_button.clicked.connect(app.quit)
                start_button.show()

            self.worker.finished.connect(switch_to_close)
            self.thread.start()

        start_button.clicked.connect(on_start_click)

        return page

    def install_linux(self):
        """Linux install page: same as Windows but with the Linux default path."""
        page = QWidget()
        vlayout = QVBoxLayout()
        hlayout = QHBoxLayout()
        # Used to build a sensible default path under the current user's home.
        user = os.getlogin()

        instructions = QLabel(
            'Now you have to select the Steam/userdata/(random numbers) folder directory on your pc\n'
            '(Default Steam userdata folder directory on your system is already in the text box)'
            )
        instructions.setWordWrap(True)
        instructions.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Default Linux Steam userdata path.
        path_input = QLineEdit(f'/home/{user}/.local/share/Steam/userdata')
        browse_button = QPushButton('Browse')
        start_button = QPushButton('Start')

        log_box = QTextEdit()
        log_box.setReadOnly(True)
        log_box.setPlaceholderText('Progress will be shown here...')

        vlayout.addWidget(instructions)
        hlayout.addWidget(path_input)
        hlayout.addWidget(browse_button)
        vlayout.addLayout(hlayout)
        vlayout.addWidget(start_button)
        vlayout.addWidget(log_box)
        page.setLayout(vlayout)

        def open_folder_dialog():
            """Open a native folder picker seeded with the current text/default."""
            start_dir = path_input.text().strip() or f'/home/{user}/.local/share/Steam/userdata'
            folder = QFileDialog.getExistingDirectory(page, 'Select Steam userdata Folder', start_dir)
            if folder:
                path_input.setText(folder)

        browse_button.clicked.connect(open_folder_dialog)

        def on_start_click():
            """Same threading setup as the Windows page -- see install_win."""
            start_button.hide()
            inputed_path = path_input.text()
            log_box.clear()

            self.thread = QThread()
            self.worker = Worker(inputed_path)
            self.worker.moveToThread(self.thread)
            self.thread.started.connect(self.worker.run)
            self.worker.progress.connect(log_box.append)
            self.worker.finished.connect(self.thread.quit)
            self.worker.finished.connect(self.worker.deleteLater)
            self.thread.finished.connect(self.thread.deleteLater)

            def switch_to_close():
                start_button.setText('Close')
                try:
                    start_button.clicked.disconnect()
                except TypeError:
                    pass
                start_button.clicked.connect(app.quit)
                start_button.show()

            self.worker.finished.connect(switch_to_close)
            self.thread.start()

        start_button.clicked.connect(on_start_click)

        return page


# --- Application entry point ----------------------------------------------
app = QApplication([])
window = MainWindow()
window.resize(500, 400)
window.show()

app.exec()
