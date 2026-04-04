import pystray
from PIL import Image, ImageDraw

import settings as _settings

LANGUAGES = [
    ("Auto-detect", "auto"),
    ("Francais",    "fr"),
    ("English",     "en"),
    ("Deutsch",     "de"),
    ("Espanol",     "es"),
    ("Italiano",    "it"),
    ("Portugues",   "pt"),
    ("Nederlands",  "nl"),
    ("Polski",      "pl"),
    ("Pусский",     "ru"),
    ("Zhongwen",    "zh"),
    ("Nihongo",     "ja"),
    ("Hangugeo",    "ko"),
    ("Arabi",       "ar"),
]


def _make_icon(enabled: bool) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    c = (76, 175, 80, 255) if enabled else (110, 110, 110, 255)

    # Mic body
    draw.rounded_rectangle([22, 5, 42, 36], radius=10, fill=c)
    # Stand arc
    draw.arc([13, 25, 51, 51], start=0, end=180, fill=c, width=4)
    # Pole
    draw.line([32, 51, 32, 58], fill=c, width=4)
    # Base
    draw.line([23, 58, 41, 58], fill=c, width=4)
    return img


class Tray:
    def __init__(
        self,
        get_settings,
        on_toggle_enabled,
        on_set_language,
        on_change_shortcut,
        on_toggle_startup,
        on_show_logs,
        on_show_server,
        on_quit,
    ):
        self._get_settings = get_settings
        self._on_toggle_enabled = on_toggle_enabled
        self._on_set_language = on_set_language
        self._on_change_shortcut = on_change_shortcut
        self._on_toggle_startup = on_toggle_startup
        self._on_show_logs = on_show_logs
        self._on_show_server = on_show_server
        self._on_quit = on_quit
        self._icon = self._create_icon()

    def _create_icon(self) -> pystray.Icon:
        lang_items = [
            pystray.MenuItem(
                label,
                lambda *_, c=code: self._on_set_language(c),
                checked=lambda item, c=code: self._get_settings()["language"] == c,
                radio=True,
            )
            for label, code in LANGUAGES
        ]

        menu = pystray.Menu(
            pystray.MenuItem("FlowVoice", None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Actif",
                lambda *_: self._on_toggle_enabled(),
                checked=lambda item: self._get_settings()["enabled"],
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Langue", pystray.Menu(*lang_items)),
            pystray.MenuItem(
                lambda item: f"Raccourci : {self._get_settings()['hotkey']}",
                lambda *_: self._on_change_shortcut(),
            ),
            pystray.MenuItem(
                lambda item: f"Serveur : {self._get_settings()['host']}:{self._get_settings()['port']}",
                lambda *_: self._on_show_server(),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Demarrer avec Windows",
                lambda *_: self._on_toggle_startup(),
                checked=lambda item: _settings.get_startup_enabled(),
            ),
            pystray.MenuItem("Journaux", lambda *_: self._on_show_logs()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quitter", lambda *_: self._on_quit()),
        )

        s = self._get_settings()
        return pystray.Icon("FlowVoice", _make_icon(s["enabled"]), "FlowVoice", menu)

    def start(self):
        self._icon.run_detached()

    def stop(self):
        try:
            self._icon.stop()
        except Exception:
            pass

    def refresh(self):
        """Update icon color and tooltip to reflect current enabled state."""
        s = self._get_settings()
        self._icon.icon = _make_icon(s["enabled"])
        self._icon.title = "FlowVoice - actif" if s["enabled"] else "FlowVoice - desactive"
