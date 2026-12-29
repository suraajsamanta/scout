"""Serve one local session. Only the open question accepts browser input."""
import json
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / 'assets/index.html'


def visible(state, live=True):
    # File fingerprints and repository metadata stay in the local journal.
    return dict(state, live=live, context={'line': state.get('context', {}).get('line', '')})


def render(state, live):
    payload = json.dumps(visible(state, live)).replace('<', r'\u003c')
    return TEMPLATE.read_text(encoding='utf8').replace('__STATE__', payload, 1)


def server(read, submit):
    root = '/' + secrets.token_urlsafe(24) + '/'

    class Handler(BaseHTTPRequestHandler):
        timeout = 5

        def log_message(self, *args):
            pass

        def send(self, obj, status=200):
            html = isinstance(obj, str)
            data = (obj if html else json.dumps(obj)).encode()
            self.send_response(status)
            self.send_header('Content-Type', ('text/html' if html else 'application/json') + '; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; "
                             "script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.headers.get('Host') != host:
                return self.send_error(403)
            if self.path == root:
                self.send(render(read(), True))
            elif self.path == root + 'state':
                self.send(visible(read()))
            else:
                self.send_error(404)

        def do_POST(self):
            if (self.headers.get('Host') != host or self.headers.get('Origin') != 'http://' + host
                    or self.path != root + 'answer' or self.headers.get_content_type() != 'application/json'):
                return self.send_error(403)
            try:
                size = int(self.headers.get('Content-Length', 0))
                if not 0 < size <= 65536:
                    return self.send_error(413)
                data = json.loads(self.rfile.read(size))
                if (not isinstance(data, dict) or type(data.get('rev')) is not int
                        or not isinstance(data.get('answer'), str)):
                    raise ValueError('Invalid response.')
                self.send(visible(submit(data['rev'], data['answer'])))
            except ValueError as exc:
                self.send({'error': str(exc)}, 409)

    http = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    host = f'127.0.0.1:{http.server_port}'
    return http, 'http://' + host + root


def serve(read, submit, auto_open):
    http, url = server(read, submit)
    with http:
        print(url, flush=True)
        if auto_open:
            webbrowser.open(url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
