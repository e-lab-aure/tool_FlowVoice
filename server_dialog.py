import logging
import threading
import tkinter as tk

import requests

_log = logging.getLogger(__name__)


class ServerDialog:
    """
    Dialog to configure the transcription server (host + port) and test the connection.
    Calls on_save(host, port) when the user confirms valid settings.
    """

    def __init__(self, root: tk.Tk, current_host: str, current_port: int, on_save, on_cancel):
        self._on_save = on_save
        self._on_cancel = on_cancel

        win = tk.Toplevel(root)
        win.title("Configuration du serveur")
        win.resizable(False, False)
        win.grab_set()
        win.attributes("-topmost", True)
        win.configure(bg="#1E1E1E")
        win.protocol("WM_DELETE_WINDOW", self._cancel)
        self._win = win

        # --- Host ---
        tk.Label(win, text="Adresse du serveur :", bg="#1E1E1E", fg="#BDBDBD",
                 font=("Segoe UI", 10), anchor="w").pack(fill=tk.X, padx=24, pady=(18, 2))
        self._host_var = tk.StringVar(value=current_host)
        tk.Entry(win, textvariable=self._host_var,
                 bg="#2C2C2C", fg="#E0E0E0", insertbackground="white",
                 relief="flat", font=("Segoe UI", 11), width=32,
                 ).pack(padx=24, ipady=6)

        # --- Port ---
        tk.Label(win, text="Port :", bg="#1E1E1E", fg="#BDBDBD",
                 font=("Segoe UI", 10), anchor="w").pack(fill=tk.X, padx=24, pady=(10, 2))
        self._port_var = tk.StringVar(value=str(current_port))
        tk.Entry(win, textvariable=self._port_var,
                 bg="#2C2C2C", fg="#E0E0E0", insertbackground="white",
                 relief="flat", font=("Segoe UI", 11), width=10,
                 ).pack(padx=24, ipady=6, anchor="w")

        # --- Test button + status ---
        test_row = tk.Frame(win, bg="#1E1E1E")
        test_row.pack(fill=tk.X, padx=24, pady=(12, 0))

        self._test_btn = tk.Button(
            test_row, text="Tester la connexion",
            command=self._test,
            bg="#1565C0", fg="white", relief="flat",
            font=("Segoe UI", 9), cursor="hand2", padx=10, pady=4,
        )
        self._test_btn.pack(side=tk.LEFT)

        self._status = tk.Label(
            test_row, text="", bg="#1E1E1E",
            font=("Segoe UI", 9), anchor="w",
        )
        self._status.pack(side=tk.LEFT, padx=(10, 0))

        # --- Save / Cancel ---
        btn_frame = tk.Frame(win, bg="#1E1E1E")
        btn_frame.pack(pady=(14, 18))
        tk.Button(btn_frame, text="Enregistrer", width=12,
                  command=self._save,
                  bg="#4CAF50", fg="white", relief="flat",
                  font=("Segoe UI", 10), cursor="hand2",
                  ).pack(side=tk.LEFT, padx=6)
        tk.Button(btn_frame, text="Annuler", width=9,
                  command=self._cancel,
                  bg="#616161", fg="white", relief="flat",
                  font=("Segoe UI", 10), cursor="hand2",
                  ).pack(side=tk.LEFT, padx=6)

        win.focus_force()

    # --- Helpers ---

    def _parse(self) -> tuple[str, int] | None:
        """Return (host, port) or None if port is invalid."""
        host = self._host_var.get().strip()
        try:
            port = int(self._port_var.get().strip())
            if not (1 <= port <= 65535):
                raise ValueError
        except ValueError:
            self._status.config(text="Port invalide (1-65535)", fg="#EF5350")
            return None
        if not host:
            self._status.config(text="Adresse vide", fg="#EF5350")
            return None
        return host, port

    # --- Actions ---

    def _test(self):
        parsed = self._parse()
        if parsed is None:
            return
        host, port = parsed
        url = f"http://{host}:{port}/languages"
        _log.info("server test: GET %s", url)
        self._status.config(text="Connexion en cours...", fg="#BDBDBD")
        self._test_btn.config(state=tk.DISABLED)

        def _do():
            try:
                resp = requests.get(url, timeout=5)
                resp.raise_for_status()
                _log.info("server test: OK (HTTP %s)", resp.status_code)
                msg, color = f"Connecte - HTTP {resp.status_code}", "#66BB6A"
            except requests.exceptions.ConnectionError:
                _log.warning("server test: connection refused at %s:%s", host, port)
                msg, color = "Connexion refusee - serveur injoignable", "#EF5350"
            except requests.exceptions.Timeout:
                _log.warning("server test: timeout at %s:%s", host, port)
                msg, color = "Timeout - pas de reponse apres 5s", "#EF5350"
            except Exception as exc:
                _log.warning("server test: error - %s", exc)
                msg, color = f"Erreur : {exc}", "#EF5350"

            try:
                self._win.after(0, lambda m=msg, c=color: (
                    self._status.config(text=m, fg=c),
                    self._test_btn.config(state=tk.NORMAL),
                ))
            except Exception:
                pass

        threading.Thread(target=_do, daemon=True).start()

    def _save(self):
        parsed = self._parse()
        if parsed is None:
            return
        host, port = parsed
        _log.info("server config saved: %s:%s", host, port)
        self._on_save(host, port)
        self._win.destroy()

    def _cancel(self):
        self._on_cancel()
        if self._win.winfo_exists():
            self._win.destroy()
