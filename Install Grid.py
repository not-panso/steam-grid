import os, sys, urllib.request, zipfile, shutil
from PyQt6.QtWidgets import QApplication, QMainWindow, QStackedWidget, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QLineEdit, QTextEdit

directdl = 'https://grid.panso.win/main.zip'

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Install Steam Grid')
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.welcome_widget = self.weclome_page()
        self.os_page = self.choose_os()
        self.win_page = self.install_win()
        # self.linux_page = self.install_linux()

        self.stack.addWidget(self.welcome_widget)
        self.stack.addWidget(self.os_page)
        self.stack.addWidget(self.win_page)
        # self.stack.addWidget(self.linux_page)

    def weclome_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        welcome_txt = QLabel('This application will install a Steam grid for your games for the account you select.')
        welcome_txt.setWordWrap(True)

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
        win_button = QPushButton('Windows')
        linux_button = QPushButton('Linux')

        win_button.clicked.connect(lambda:self.stack.setCurrentWidget(self.win_page))
        # linux_button_button.clicked.connect(lambda:self.stack.setCurrentWidget(self.linux_page))

        vlayout.addWidget(choose_txt)
        hlayout.addWidget(win_button)
        hlayout.addWidget(linux_button)
        vlayout.addLayout(hlayout)
        page.setLayout(vlayout)

        return page
    
    def install_win(self):
        page = QWidget()
        layout = QVBoxLayout()

        instructions = QLabel('Now you have to select the Steam/userdata/(random numbers) folder directory on your pc\n'
                        r'(Default Steam userdata folder directory on your system is: C:\Program Files(x86)\Steam\Userdata)')
        instructions.setWordWrap(True)
        path_input = QLineEdit(r'C:\Program FIles (86)\Steam\userdata')
        start_button = QPushButton('Start')

        log_box = QTextEdit()
        log_box.setReadOnly(True)
        log_box.setPlaceholderText("Progress will be shown here...")

        layout.addWidget(instructions)
        layout.addWidget(path_input)
        layout.addWidget(start_button)
        layout.addWidget(log_box)
        page.setLayout(layout)
        
        return page


app = QApplication([])

window = MainWindow()
window.show()

app.exec()
