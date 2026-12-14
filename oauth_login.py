"""Local Onshape OAuth bootstrap; credentials never enter source or logs."""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import queue
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlencode, urlsplit, parse_qs
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
import webbrowser

REDIRECT = "http://localhost:8765"
AUTH = "https://oauth.onshape.com/oauth/authorize"
TOKEN = "https://oauth.onshape.com/oauth/token"


class LoginError(Exception):
    pass


def authorization_url(client_id, state):
    return AUTH + "?" + urlencode({
        "response_type": "code", "client_id": client_id,
        "redirect_uri": REDIRECT, "state": state,
    })


def callback_code(path, expected_state):
    parts = urlsplit(path)
    if parts.path != "/" or parts.scheme or parts.netloc:
        raise LoginError("Unexpected callback path.")
    query = parse_qs(parts.query, keep_blank_values=True)
    state = query.get("state", [])
    if len(state) != 1 or not secrets.compare_digest(
        state[0].encode("utf-8"), expected_state.encode("utf-8")
    ):
        raise LoginError("Invalid OAuth state.")
    if "error" in query:
        raise LoginError("Onshape authorization was denied.")
    codes = query.get("code", [])
    if len(codes) != 1 or not codes[0]:
        raise LoginError("No valid authorization code.")
    return codes[0]


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def token_request(client_id, client_secret, **grant):
    req = Request(TOKEN, data=urlencode({
        "client_id": client_id, "client_secret": client_secret, **grant,
    }).encode("ascii"), headers={"Content-Type": "application/x-www-form-urlencoded",
                                 "Accept": "application/json"}, method="POST")
    try:
        with build_opener(NoRedirect()).open(req, timeout=30) as resp:
            value = json.loads(resp.read(65536))
    except HTTPError as exc:
        raise LoginError(f"Onshape token request failed (HTTP {exc.code}).") from None
    except (URLError, OSError, ValueError):
        raise LoginError("Onshape token request failed.") from None
    if not isinstance(value, dict):
        raise LoginError("Invalid token response.")
    if not all(isinstance(value.get(k), str) and value[k] for k in ("access_token", "refresh_token")):
        raise LoginError("Onshape did not return both tokens.")
    if str(value.get("token_type", "")).lower() != "bearer":
        raise LoginError("Unexpected token type.")
    try:
        lifetime = int(value["expires_in"])
    except (KeyError, ValueError, TypeError):
        raise LoginError("Missing or invalid token lifetime.") from None
    if not 0 < lifetime <= 86400:
        raise LoginError("Invalid token lifetime.")
    return {"access_token": value["access_token"], "refresh_token": value["refresh_token"],
            "expires_at": time.time() + lifetime}


def receive_code(client_id, *, open_browser=webbrowser.open, timeout=180, port=8765, state=None):
    state = state or secrets.token_urlsafe(32)
    result = []
    expected_host = f"localhost:{port}"

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(3)
            super().setup()

        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.headers.get("Host", "").lower() != expected_host:
                self.send_error(400, "Invalid callback host")
                return
            try:
                code = callback_code(self.path, state)
            except LoginError as exc:
                if str(exc) == "Onshape authorization was denied.":
                    result.append(exc)
                self.send_error(400, "Authorization not accepted")
                return
            result.append(code)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(b"Authorization received. You can close this browser tab.")

        def log_error(self, *_):
            pass

    try:
        server = HTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        raise LoginError("Local callback port 8765 is already in use.") from None
    with server:
        server.timeout = 0.5
        if not open_browser(authorization_url(client_id, state)):
            raise LoginError("Could not open the default browser.")
        deadline = time.monotonic() + timeout
        while not result and time.monotonic() < deadline:
            server.handle_request()
    if not result:
        raise LoginError("Authorization timed out.")
    if isinstance(result[0], LoginError):
        raise result[0]
    return result[0]


def login(client_id, client_secret):
    code = receive_code(client_id)
    return token_request(client_id, client_secret, grant_type="authorization_code",
                         code=code, redirect_uri=REDIRECT)


def refresh(client_id, client_secret, refresh_token):
    return token_request(client_id, client_secret, grant_type="refresh_token",
                         refresh_token=refresh_token)


class Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]


def dpapi(data, *, decrypt=False):
    """Encrypt for the current Windows user using the OS Data Protection API."""
    if os.name != "nt":
        raise LoginError("Windows credential storage is unavailable.")
    buf = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    source = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte)))
    target = Blob()
    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    func = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    func.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p,
                     ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
    func.restype = wintypes.BOOL
    try:
        if not func(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(target)):
            raise LoginError("Windows credential protection failed.")
        return ctypes.string_at(target.pbData, target.cbData)
    finally:
        if target.pbData:
            ctypes.memset(target.pbData, 0, target.cbData)
            kernel.LocalFree(target.pbData)
        ctypes.memset(buf, 0, len(data))


def vault_path():
    return Path(os.environ["LOCALAPPDATA"]) / "BrainboxOnshape" / "oauth.dpapi"


def save_grant(path, client_id, client_secret, token):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = dpapi(json.dumps({"client_id": client_id, "client_secret": client_secret,
                            "refresh_token": token["refresh_token"]}).encode("utf-8"))
    temporary = path.with_suffix(".tmp")
    temporary.write_bytes(data)
    temporary.replace(path)


def load_grant(path):
    return json.loads(dpapi(path.read_bytes(), decrypt=True))


def main():
    import tkinter as tk
    from tkinter import ttk, messagebox

    root = tk.Tk()
    root.title("Brainbox Onshape Login")
    root.resizable(False, False)
    panel = ttk.Frame(root, padding=18)
    panel.grid()
    ttk.Label(panel, text="Onshape OAuth", font=("Segoe UI", 17, "bold")).grid(row=0, columnspan=2, sticky="w")
    ttk.Label(panel, text="Register a Connected Desktop App with read-only permissions.\nRedirect: " + REDIRECT).grid(row=1, columnspan=2, sticky="w", pady=8)
    client_id, client_secret = tk.StringVar(), tk.StringVar()
    remember = tk.BooleanVar(value=True)
    for row, label, var in [(2, "Client ID", client_id), (3, "Client Secret", client_secret)]:
        ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w", pady=4)
        ttk.Entry(panel, textvariable=var, width=47, show="*" if row == 3 else "").grid(row=row, column=1, pady=4)
    ttk.Checkbutton(panel, text="Remember grant (encrypted for this Windows user)", variable=remember).grid(row=4, columnspan=2, sticky="w")
    status = tk.StringVar(value="Enter the OAuth application credentials.")
    ttk.Label(panel, textvariable=status, wraplength=480).grid(row=6, columnspan=2, sticky="w", pady=8)
    results = queue.Queue()
    session = {}
    busy = False
    path = vault_path()

    def start(kind):
        nonlocal busy
        if busy:
            return
        cid, secret = client_id.get().strip(), client_secret.get()
        keep = remember.get()
        if not cid or not secret:
            status.set("Client ID and Client Secret are required.")
            return
        previous = session.get("refresh_token")
        if kind == "refresh" and not previous:
            try:
                grant = load_grant(path)
                if grant["client_id"] != cid or grant["client_secret"] != secret:
                    raise LoginError("Stored grant belongs to different credentials.")
                previous = grant["refresh_token"]
            except (OSError, ValueError, KeyError, LoginError):
                status.set("No matching stored grant. Sign in first.")
                return
        busy = True
        for button in buttons:
            button.configure(state="disabled")
        status.set("Waiting for Onshape authorization..." if kind == "login" else "Refreshing access...")

        def worker():
            try:
                token = login(cid, secret) if kind == "login" else refresh(cid, secret, previous)
                message = "Access granted. Temporary token available."
                try:
                    if keep:
                        save_grant(path, cid, secret, token)
                    else:
                        path.unlink(missing_ok=True)
                except (OSError, LoginError):
                    message = "Access granted, but local grant storage could not be updated. Refresh remains available in this session."
                results.put((token, message))
            except LoginError as exc:
                results.put((None, str(exc)))
            except Exception:
                results.put((None, "Operation failed. Check local configuration."))
        threading.Thread(target=worker, daemon=True).start()

    def poll():
        nonlocal busy
        try:
            token, message = results.get_nowait()
            busy = False
            if token:
                session.clear()
                session.update(token)
            status.set(message)
            for button in buttons:
                button.configure(state="normal")
        except queue.Empty:
            pass
        root.after(100, poll)

    def copy_access():
        if session.get("expires_at", 0) < time.time() + 60:
            status.set("No usable access token. Sign in or refresh first.")
            return
        if not messagebox.askyesno("Temporary credential", "Copy a temporary Onshape access token? Only paste it into a PRIVATE GitHub Actions secret. Clipboard history or other apps may retain it."):
            return
        token = session["access_token"]
        root.clipboard_clear()
        root.clipboard_append(token)
        status.set("Copied temporary token. Paste into DUTCHMAN_ONSHAPE_BEARER_TOKEN. Clipboard clears in 60 seconds if unchanged.")
        def clear():
            try:
                if root.clipboard_get() == token:
                    root.clipboard_clear()
            except tk.TclError:
                pass
        root.after(60000, clear)

    def forget():
        if not messagebox.askyesno("Forget locally", "Remove the locally stored grant? Revoke authorization in Onshape separately if needed."):
            return
        try:
            path.unlink(missing_ok=True)
            session.clear()
            client_secret.set("")
            status.set("Local grant removed.")
        except OSError:
            status.set("Could not remove local grant.")

    actions = ttk.Frame(panel)
    actions.grid(row=5, columnspan=2, pady=12)
    buttons = []
    for label, command in [("Sign in", lambda: start("login")), ("Refresh", lambda: start("refresh")),
                           ("Copy access token", copy_access), ("Forget", forget)]:
        button = ttk.Button(actions, text=label, command=command)
        button.pack(side="left", padx=3)
        buttons.append(button)
    if path.exists():
        try:
            grant = load_grant(path)
            client_id.set(grant["client_id"])
            client_secret.set(grant["client_secret"])
            status.set("Encrypted local grant found. Click Refresh.")
        except Exception:
            status.set("Stored grant could not be opened. Sign in again.")
    root.after(100, poll)
    root.mainloop()


if __name__ == "__main__":
    main()
