from __future__ import annotations

from typing import Optional
import sounddevice as sd
from comtypes import CLSCTX_ALL, COMError
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume, EDataFlow, DEVICE_STATE


def get_default_device_id() -> str:
    default_id = "default-capture"
    try:
        default_mic = AudioUtilities.GetMicrophone()
        if default_mic:
            real_id = default_mic.GetId()
            if isinstance(real_id, str) and real_id:
                default_id = real_id
    except Exception:
        pass
    return default_id


def get_default_input_name() -> str:
    try:
        default_input, _ = sd.default.device
        if default_input is None or default_input < 0:
            return "Default microphone"
        info = sd.query_devices(default_input)
        return str(info.get("name", "Default microphone"))
    except Exception:
        return "Default microphone"


def _volume_interface(device):
    interface = device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return interface.QueryInterface(IAudioEndpointVolume)


def get_default_microphone_endpoint():
    try:
        device = AudioUtilities.GetMicrophone()
        if device is None:
            return None
        return _volume_interface(device)
    except Exception:
        return None


def get_default_microphone_level() -> Optional[int]:
    endpoint_volume = get_default_microphone_endpoint()
    if endpoint_volume is None:
        return None

    try:
        scalar = endpoint_volume.GetMasterVolumeLevelScalar()
        return max(0, min(100, int(round(float(scalar) * 100))))
    except Exception:
        return None


def set_default_microphone_level(level_percent: int) -> bool:
    endpoint_volume = get_default_microphone_endpoint()
    if endpoint_volume is None:
        return False

    try:
        scalar = max(0.0, min(1.0, level_percent / 100.0))
        endpoint_volume.SetMasterVolumeLevelScalar(scalar, None)
        return True
    except Exception:
        return False


def get_all_capture_devices():
    try:
        return AudioUtilities.GetAllDevices(
            EDataFlow.eCapture.value, DEVICE_STATE.ACTIVE.value
        )
    except Exception:
        return []


def get_mute_endpoint(device_id: str):
    if not device_id:
        return get_default_microphone_endpoint()
    device = AudioUtilities.GetDeviceEnumerator().GetDevice(device_id)
    if device.GetState() != DEVICE_STATE.ACTIVE.value:
        return None
    return _volume_interface(device)


def _device_volume(device_id: str):
    for device in get_all_capture_devices():
        if device.id == device_id:
            return device.EndpointVolume
    if device_id == "default-capture" or device_id == get_default_device_id():
        return get_default_microphone_endpoint()
    return None


def get_device_volume_level(device_id: str) -> Optional[int]:
    try:
        volume = _device_volume(device_id)
        if volume is not None:
            return max(0, min(100, round(volume.GetMasterVolumeLevelScalar() * 100)))
    except (OSError, COMError):
        return None
    return None


def set_device_volume_level(device_id: str, level_percent: int) -> bool:
    try:
        volume = _device_volume(device_id)
        if volume is None:
            return False
        volume.SetMasterVolumeLevelScalar(max(0, min(100, level_percent)) / 100, None)
        return True
    except (OSError, COMError):
        return False
