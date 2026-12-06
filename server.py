#!/usr/bin/env python3
"""Local Wi-Fi message hub for 10 ESP32 cars and the road dashboard."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import json
import queue
import threading

HERE = Path(__file__).parent
subscribers = []
lock = threading.Lock()
car_inboxes = {number: queue.Queue() for number in range(1, 11)}

def publish(message):
    with lock:
        for client in subscribers[:]:
            try:
                client.put_nowait(message)
            except Exception:
                subscribers.remove(client)

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(HERE), **kwargs)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.end_headers()

    def do_POST(self):
        if self.path != '/api/messages':
            self.send_error(404)
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            body = json.loads(self.rfile.read(length))
            sender = int(body['sender'])
            text = str(body.get('text', 'ESP32 message'))[:120]
            targets = body.get('targets', 'all')
            if not 1 <= sender <= 10:
                raise ValueError('sender must be 1 through 10')
            if targets != 'all':
                targets = sorted({int(n) for n in targets if 1 <= int(n) <= 10 and int(n) != sender})
                if not targets:
                    raise ValueError('targets must contain a car number from 1 through 10')
            message = {'sender': sender, 'targets': targets, 'text': text, 'source': body.get('source', 'ESP32')}
            delivery_list = [number for number in range(1, 11) if number != sender] if targets == 'all' else targets
            for car_id in delivery_list:
                car_inboxes[car_id].put(message)
            publish(message)
            response = json.dumps({'ok': True, 'message': message}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(response)))
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(response)
        except (json.JSONDecodeError, KeyError, ValueError, TypeError) as error:
            response = json.dumps({'ok': False, 'error': str(error)}).encode()
            self.send_response(400)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(response)))
            self.end_headers()
            self.wfile.write(response)

    def do_GET(self):
        if self.path.startswith('/api/cars/') and self.path.endswith('/next'):
            try:
                car_id = int(self.path.split('/')[3])
                if not 1 <= car_id <= 10:
                    raise ValueError()
                message = car_inboxes[car_id].get_nowait()
                response = json.dumps(message).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(response)))
                self.end_headers()
                self.wfile.write(response)
            except queue.Empty:
                self.send_response(204)
                self.end_headers()
            except ValueError:
                self.send_error(404)
            return
        if self.path != '/events':
            return super().do_GET()
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('Connection', 'keep-alive')
        self.end_headers()
        client = queue.Queue()
        with lock:
            subscribers.append(client)
        try:
            while True:
                try:
                    message = client.get(timeout=15)
                    self.wfile.write(f'data: {json.dumps(message)}\n\n'.encode())
                except queue.Empty:
                    self.wfile.write(b': keepalive\n\n')
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            with lock:
                if client in subscribers:
                    subscribers.remove(client)

if __name__ == '__main__':
    print('Dashboard: http://YOUR-COMPUTER-IP:8000')
    ThreadingHTTPServer(('0.0.0.0', 8000), Handler).serve_forever()
