#!/usr/bin/env python3
"""
Opens the visualizer in your browser (Python 3, standard library only). From the repository folder:

    python3 visualizer/serve.py          # port 8000, or the next free port
    python3 visualizer/serve.py 8080     # a port of your choice

It serves this repository read-only on 127.0.0.1 (your own computer only; nothing is sent anywhere) and opens the
start page, visualizer/index.html. Press Ctrl+C to stop.
"""
import functools
import http.server
import os
import socketserver
import sys
import threading
import webbrowser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    try:
        wanted = int(sys.argv[1]) if len(sys.argv) > 1 else None
    except ValueError:
        sys.exit("usage: python3 visualizer/serve.py [port]")
    handler = functools.partial(Quiet, directory=ROOT)
    httpd = None
    for port in ([wanted] if wanted else range(8000, 8050)):
        try:
            httpd = Server(("127.0.0.1", port), handler)
            break
        except OSError:
            if wanted:
                sys.exit(f"port {wanted} is in use; try another one, e.g. python3 visualizer/serve.py 9000")
    if httpd is None:
        sys.exit("no free port between 8000 and 8049; give one, e.g. python3 visualizer/serve.py 9000")
    url = f"http://127.0.0.1:{port}/visualizer/index.html"
    print(f"Visualizer: {url}   (Ctrl+C to stop)")
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    with httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nstopped")


if __name__ == "__main__":
    main()
