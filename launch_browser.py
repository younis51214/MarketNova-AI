import webbrowser
from threading import Timer


def open_browser():
    webbrowser.open("http://127.0.0.1:8501/")


def launch_browser():
    timer = Timer(2, open_browser)
    timer.daemon = True
    timer.start()