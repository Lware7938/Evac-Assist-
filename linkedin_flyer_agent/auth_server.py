"""Minimal OAuth callback server for LinkedIn authentication."""

import http.server
import threading
import urllib.parse


class OAuthCallbackHandler(http.server.BaseHTTPRequestHandler):
    """Handles the OAuth redirect and captures the authorization code."""

    auth_code: str | None = None

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        if "code" in params:
            OAuthCallbackHandler.auth_code = params["code"][0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(
                b"<html><body><h2>Authorization successful!</h2>"
                b"<p>You can close this window and return to the terminal.</p>"
                b"</body></html>"
            )
        else:
            error = params.get("error", ["unknown"])[0]
            self.send_response(400)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(
                f"<html><body><h2>Authorization failed: {error}</h2></body></html>".encode()
            )

    def log_message(self, format, *args):
        pass  # Suppress default logging


def wait_for_auth_code(port: int = 8080, timeout: int = 120) -> str | None:
    """Start a temporary server and wait for the OAuth callback."""
    server = http.server.HTTPServer(("localhost", port), OAuthCallbackHandler)
    server.timeout = timeout
    OAuthCallbackHandler.auth_code = None

    thread = threading.Thread(target=server.handle_request)
    thread.start()
    thread.join(timeout=timeout)

    server.server_close()
    return OAuthCallbackHandler.auth_code
