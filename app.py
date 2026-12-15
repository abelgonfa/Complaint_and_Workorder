#!/usr/bin/env python3
"""Start the Complaint & Work Order System:  python app.py"""
import threading, webbrowser
from http.server import ThreadingHTTPServer
import config, database
from server import Handler

def main():
    database.init_db()
    url = f"http://localhost:{config.PORT}"
    #print(f"Running at {url}   (Ctrl+C to stop)\nData file: {config.DB_PATH}")
    #if config.OPEN_BROWSER:
        #threading.Timer(1, lambda: webbrowser.open(url)).start()
    ThreadingHTTPServer((config.HOST, config.PORT), Handler).serve_forever()

if __name__ == "__main__":
    main()
