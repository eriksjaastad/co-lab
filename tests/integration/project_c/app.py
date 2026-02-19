from http.server import HTTPServer, BaseHTTPRequestHandler
import sys
import json

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/openapi.json":
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            schema = {
                "paths": {
                    "/": {"get": {}},
                    "/broken": {"get": {}}
                }
            }
            self.wfile.write(json.dumps(schema).encode())
        elif self.path == "/broken":
            self.send_response(500)
            self.end_headers()
            self.wfile.write(b"Broken")
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")

if __name__ == "__main__":
    port = 8080
    server = HTTPServer(('localhost', port), Handler)
    print(f"Starting on {port}")
    sys.stdout.flush()
    server.serve_forever()
