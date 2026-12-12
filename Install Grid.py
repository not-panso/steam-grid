import os, sys, urllib.request, zipfile, shutil
from PyQt6.QtCore import Qt, QObject, QThread, pyqtSignal
from PyQt6.QtWidgets import QApplication, QMainWindow, QStackedWidget, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QLineEdit, QTextEdit, QFileDialog

directdl = 'https://file.panso.win/main.zip'
output = 'main.zip'


class Worker(QObject):
    progress = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, inputed_path):
        super().__init__()
        self.inputed_path = inputed_path

    def run(self):
        self.progress.emit("Do not close the app!\n")
        try:
            target_dir = os.path.abspath(self.inputed_path.strip().strip('"'))
            if not os.path.isdir(target_dir):
                self.progress.emit(f"Error: Folder not found: '{target_dir}'")
                return

            zip_path = os.path.join(target_dir, output)

            self.progress.emit("Downloading grid...")
            req = urllib.request.Request(
                directdl,
                headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(req, timeout=30) as response, open(zip_path, "wb") as out_file:
                shutil.copyfileobj(response, out_file)

            self.progress.emit("Extracting files directly into target folder...")
            with zipfile.ZipFile(zip_path, "r") as zip_ref:
                for member in zip_ref.infolist():
                    if member.is_dir():
                        continue

                    rel_parts = member.filename.lstrip("/").split("/")
                    if not rel_parts or any(p in ("", "..") for p in rel_parts):
                        continue

                    dest_file = os.path.abspath(os.path.join(target_dir, *rel_parts))
                    if not dest_file.startswith(target_dir + os.sep):
                        continue

                    os.makedirs(os.path.dirname(dest_file), exist_ok=True)
                    with zip_ref.open(member, "r") as src, open(dest_file, "wb") as dst:
                        shutil.copyfileobj(src, dst)

            self.progress.emit("Deleting temporary ZIP file...")
            if os.path.exists(zip_path):
                os.remove(zip_path)

            self.progress.emit("\nAll done!")

        except Exception as e:
            self.progress.emit(f"\nAN ERROR OCCURRED: {e}")
        finally:
            self.finished.emit()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Install Steam Grid')
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.welcome_widget = self.weclome_page()
        self.os_page = self.choose_os()
        self.win_page = self.install_win()
        self.linux_page = self.install_linux()

        self.stack.addWidget(self.welcome_widget)
        self.stack.addWidget(self.os_page)
        self.stack.addWidget(self.win_page)
        self.stack.addWidget(self.linux_page)

    def weclome_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        welcome_txt = QLabel('This application will install a Steam grid for your games for the account you select.')
        welcome_txt.setWordWrap(True)
        welcome_txt.setAlignment(Qt.AlignmentFlag.AlignCenter)

        continue_button = QPushButton('Continue')
        cancel_button = QPushButton('Cancel')
        cancel_button.clicked.connect(self.close)
        continue_button.clicked.connect(lambda: self.stack.setCurrentWidget(self.os_page))

        layout.addWidget(welcome_txt)
        layout.addWidget(continue_button)
        layout.addWidget(cancel_button)
        page.setLayout(layout)

        return page

    def choose_os(self):
        page = QWidget()
        vlayout = QVBoxLayout()
        hlayout = QHBoxLayout()

        choose_txt = QLabel('Choose which OS you are using:')
        choose_txt.setWordWrap(True)
        choose_txt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        win_button = QPushButton('Windows')
        linux_button = QPushButton('Linux')

        win_button.clicked.connect(lambda: self.stack.setCurrentWidget(self.win_page))
        linux_button.clicked.connect(lambda: self.stack.setCurrentWidget(self.linux_page))

        vlayout.addWidget(choose_txt)
        hlayout.addWidget(win_button)
        hlayout.addWidget(linux_button)
        vlayout.addLayout(hlayout)
        page.setLayout(vlayout)

        return page

    def install_win(self):
        page = QWidget()
        vlayout = QVBoxLayout()
        hlayout = QHBoxLayout()

        instructions = QLabel(
            r'Now you have to select the Steam\userdata\(random numbers) folder directory on your pc\n'
            '(Default Steam userdata folder directory on your system is already in the text box)'
            )
        instructions.setWordWrap(True)
        instructions.setAlignment(Qt.AlignmentFlag.AlignCenter)
        path_input = QLineEdit(r'C:\Program Files (x86)\Steam\userdata')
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
            start_dir = path_input.text().strip() or r'C:\Program Files (x86)\Steam\userdata'
            folder = QFileDialog.getExistingDirectory(page, 'Select Steam userdata Folder', start_dir)
            if folder:
                path_input.setText(folder)

        browse_button.clicked.connect(open_folder_dialog)

        def on_start_click():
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

    def install_linux(self):
        page = QWidget()
        vlayout = QVBoxLayout()
        hlayout = QHBoxLayout()
        user = os.getlogin()

        instructions = QLabel(
            'Now you have to select the Steam/userdata/(random numbers) folder directory on your pc\n'
            '(Default Steam userdata folder directory on your system is already in the text box)'
            )
        instructions.setWordWrap(True)
        instructions.setAlignment(Qt.AlignmentFlag.AlignCenter)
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
            start_dir = path_input.text().strip() or f'/home/{user}/.local/share/Steam/userdata'
            folder = QFileDialog.getExistingDirectory(page, 'Select Steam userdata Folder', start_dir)
            if folder:
                path_input.setText(folder)

        browse_button.clicked.connect(open_folder_dialog)


        def on_start_click():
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

app = QApplication([])
window = MainWindow()
window.resize(500, 400)
window.show()

app.exec()
