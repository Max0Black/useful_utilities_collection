from comtypes import COMError
from PySide6.QtCore import QObject, QSettings, QTimer, Signal

from useful_utilities_collection.core.translation import t
from useful_utilities_collection.services import audio_backend


class MuteService(QObject):
    """Own the selected capture endpoint and publish its verified Windows state."""

    changed = Signal()
    failed = Signal(str, str)

    def __init__(self, parent):
        super().__init__(parent)
        self.settings = QSettings("UsefulUtilitiesCollection", "UsefulUtilitiesCollection")
        self.device_id = self.settings.value("mute/device", "")
        self.device_name = self.settings.value("mute/name", "")
        self.muted: bool | None = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(500)
        self.poll()

    def select(self, device_id: str, name: str) -> None:
        self.device_id = device_id
        self.device_name = name if device_id else ""
        self.settings.setValue("mute/device", self.device_id)
        self.settings.setValue("mute/name", self.device_name)
        self.muted = self._read()
        self.changed.emit()

    def _read(self, *, toggle=False) -> bool | None:
        try:
            endpoint = audio_backend.get_mute_endpoint(self.device_id)
            if endpoint is None:
                return None
            muted = bool(endpoint.GetMute())
            if not toggle:
                return muted
            endpoint.SetMute(not muted, None)
            actual = bool(endpoint.GetMute())
        except (OSError, COMError, ValueError):
            return None
        if actual == muted:
            self.failed.emit(t("mute.toggle"), t("mute.failed"))
        return actual

    def poll(self) -> None:
        muted = self._read()
        if muted != self.muted:
            self.muted = muted
            self.changed.emit()

    def toggle(self) -> None:
        self.muted = self._read(toggle=True)
        if self.muted is None:
            self.failed.emit(t("mute.toggle"), t("mute.unknown"))
        self.changed.emit()
