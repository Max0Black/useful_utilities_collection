"""Application theme, centralized design system tokens, and stylesheet definition."""

# ── Design Tokens: Colors ─────────────────────────────────────────────
# Core Brand & State
PRIMARY = "#4264dc"
PRIMARY_HOVER = "#5075ef"
ACCENT = "#93b4ff"
ACCENT_BG = "#233352"
SUCCESS = "#61d6ae"
SUCCESS_BG = "#163633"
DANGER = "#ff868f"
DANGER_BG = "#43252e"

# Surfaces & Backgrounds
BG_BASE = "#0e121b"
BG_SURFACE = "#181f2c"
BG_INPUT = "#111824"
BG_HOVER = "#202b3d"
BG_PROGRESS = "#0f141a"    # Track backgrounds
BG_TOAST = "#1f3a6e"

# Borders & Dividers
BORDER_SUBTLE = "#232c3c"
BORDER_DEFAULT = "#2a3548"
BORDER_HOVER = "#526683"

# Typography Colors
TEXT_PRIMARY = "#f5f8ff"
TEXT_DEFAULT = "#e5eaf4"
TEXT_MUTED = "#a3b1c8"
TEXT_DISABLED = "#75839a"

# ── Design Tokens: Spacing & Radii Scale ──────────────────────────────
RADIUS_SM = "6px"
RADIUS_MD = "8px"
RADIUS_LG = "10px"
RADIUS_XL = "13px"

PAD_BTN_SM = "8px 14px"
PAD_BTN = "10px 14px"
PAD_BTN_LG = "9px 16px"
PAD_INPUT = "7px 12px"
PAD_TAG = "2px 6px"

# ── Stylesheet Construction ───────────────────────────────────────────
def generate_style() -> str:
    """Builds and returns the global application stylesheet from design tokens."""
    return f"""
QMainWindow {{
    background: {BG_BASE};
}}

QWidget {{
    color: {TEXT_DEFAULT};
    font-family: "Segoe UI";
    font-size: 10pt;
}}

QLabel {{
    background: transparent;
}}

QStackedWidget#ContentStack, QScrollArea#PageScroll,
QScrollArea#PageScroll > QWidget > QWidget {{
    background: {BG_BASE};
    border: none;
}}

QScrollBar:vertical {{
    background: {BG_BASE};
    width: 10px;
    border-radius: 5px;
}}

QScrollBar::handle:vertical {{
    background: {BORDER_DEFAULT};
    border-radius: 5px;
    min-height: 24px;
}}

QScrollBar::handle:vertical:hover {{
    background: {BORDER_HOVER};
}}

/* ── Sidebar ────────────────────────────────────────────────── */
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QWidget#Sidebar {{
    background: #131a26;
    border-right: 1px solid {BORDER_SUBTLE};
    min-width: 220px;
    max-width: 240px;
}}

QLabel#SidebarTitle {{
    color: {TEXT_PRIMARY};
    font-size: 15pt;
    font-weight: 700;
}}

QLabel#SidebarVersion {{
    background: {BG_HOVER};
    color: {TEXT_DEFAULT};
    border-radius: {RADIUS_SM};
    padding: 3px 7px;
    font-size: 9pt;
}}

QPushButton#SidebarIconButton {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: {RADIUS_MD};
    padding: 10px 12px;
    text-align: left;
    color: {TEXT_MUTED};
    font-weight: 600;
}}

QPushButton#SidebarIconButton:hover {{
    background: {BG_HOVER};
    color: {TEXT_PRIMARY};
}}

QPushButton#SidebarIconButton:checked {{
    background: #304466;
    color: {TEXT_PRIMARY};
    font-weight: 700;
}}

QPushButton#SidebarIconButton:focus {{
    border-color: {BORDER_HOVER};
}}

QLabel#PageSubtitle {{
    color: {TEXT_MUTED};
    font-size: 10pt;
}}

QLabel#DetailValue {{
    color: {ACCENT};
    font-weight: 600;
}}

QLabel#MuteStatus {{
    color: {TEXT_MUTED};
    font-weight: 600;
    font-size: 11pt;
}}

QLabel#MuteStatus[state="live"] {{ color: {SUCCESS}; }}
QLabel#MuteStatus[state="muted"] {{ color: {DANGER}; }}

/* ── Typographic Scale ──────────────────────────────────────── */
QLabel#PageTitle {{
    color: {TEXT_PRIMARY};
    font-size: 18pt;
    font-weight: 700;
}}

QLabel#SectionTitle {{
    color: {TEXT_PRIMARY};
    font-size: 11pt;
    font-weight: 600;
}}

QLabel#MutedText, QLabel#VolumeMetricCaption, QLabel#AboutFieldLabel, QLabel#AboutCopyright {{
    color: {TEXT_MUTED};
    font-size: 9pt;
}}

QLabel#CardValue, QLabel#VolumeMetricValue {{
    color: {TEXT_DEFAULT};
    font-size: 18pt;
    font-weight: 700;
}}

QLabel#CardValue[role="success"] {{ color: {SUCCESS}; }}
QLabel#CardValue[role="danger"]  {{ color: {DANGER}; }}
QLabel#CardValue[role="accent"], QLabel#VolumeMetricValue[accent="true"] {{ color: {ACCENT}; }}

/* ── Panels & Cards ─────────────────────────────────────────── */
QFrame#Panel, QDialog#GuardExitDialog {{
    background: {BG_SURFACE};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_XL};
}}

QFrame#VolumeMetricCard {{
    background: {BG_INPUT};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_LG};
}}

/* ── Mic Tag Frames ─────────────────────────────────────────── */
QFrame#MicTagActive, QFrame#MicTagActiveSelected,
QFrame#MicTagSelected, QFrame#MicTagInactive {{
    border-radius: {RADIUS_MD};
    padding: {PAD_TAG};
    border: 1px solid {BORDER_DEFAULT};
    background: {BG_SURFACE};
}}

QFrame#MicTagActive, QFrame#MicTagActiveSelected {{
    background: {SUCCESS_BG};
    border-color: {SUCCESS};
}}

QFrame#MicTagActive QLabel, QFrame#MicTagActiveSelected QLabel {{
    color: {SUCCESS};
}}

QFrame#MicTagActiveSelected {{ border-color: {ACCENT}; }}
QFrame#MicTagSelected {{
    background: {ACCENT_BG};
    border-color: {ACCENT};
}}

QFrame#MicTagSelected QLabel {{
    color: {ACCENT};
}}

QFrame#MicTagInactive:hover {{ border-color: {BORDER_HOVER}; }}
QFrame#MicTagInactive QLabel {{
    color: {TEXT_MUTED};
}}

QLabel#MicTagIcon, QLabel#MicTagText, QLabel#MicTagDot {{
    font-size: 9pt;
    font-weight: 600;
}}

/* ── Buttons ────────────────────────────────────────────────── */
QPushButton {{
    background: {BG_SURFACE};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_LG};
    padding: {PAD_BTN};
    text-align: left;
    color: {TEXT_DEFAULT};
}}

QPushButton:hover {{
    background: {BG_HOVER};
    border-color: {BORDER_HOVER};
}}

QPushButton:checked {{
    background: {PRIMARY};
    border-color: {PRIMARY};
    color: {TEXT_PRIMARY};
}}

QPushButton#PrimaryButton, QPushButton#DangerButton,
QPushButton#SmallPrimaryButton, QPushButton#SmallSecondaryButton,
QPushButton#SmallDangerButton, QPushButton#ExitCancelButton,
QPushButton#ExitQuitButton {{
    text-align: center;
    font-weight: 600;
}}

QPushButton#PrimaryButton {{
    background: {PRIMARY};
    border: none;
    padding: {PAD_BTN_LG};
    color: {TEXT_PRIMARY};
}}

QPushButton#PrimaryButton:hover {{
    background: {PRIMARY_HOVER};
}}

QPushButton#DangerButton, QPushButton#ExitQuitButton {{
    background: {DANGER_BG};
    border: 1px solid {DANGER};
    padding: {PAD_BTN_LG};
    color: {TEXT_PRIMARY};
}}

QPushButton#DangerButton:hover, QPushButton#ExitQuitButton:hover {{
    background: #73323f;
}}

QPushButton#ExitCancelButton {{
    background: {BG_INPUT};
    border: 1px solid {BORDER_DEFAULT};
    padding: {PAD_BTN_LG};
    color: {TEXT_DEFAULT};
}}

QPushButton#ExitCancelButton:hover {{
    background: {BG_HOVER};
    border-color: {BORDER_HOVER};
}}

QPushButton#SmallPrimaryButton, QPushButton#SmallSecondaryButton, QPushButton#SmallDangerButton {{
    border-radius: {RADIUS_MD};
    padding: {PAD_BTN_SM};
    font-size: 9pt;
}}

QPushButton#SmallPrimaryButton {{
    background: {PRIMARY};
    border: none;
    color: {TEXT_PRIMARY};
}}

QPushButton#SmallPrimaryButton:hover {{
    background: {PRIMARY_HOVER};
}}

QPushButton#SmallSecondaryButton {{
    background: {BG_INPUT};
    color: {TEXT_MUTED};
}}

QPushButton#SmallSecondaryButton:hover {{
    background: {BG_HOVER};
    color: {TEXT_DEFAULT};
}}

QPushButton#SmallDangerButton {{
    background: {DANGER_BG};
    border: 1px solid {DANGER};
    color: {TEXT_PRIMARY};
}}

QPushButton#SmallDangerButton:hover {{
    background: #73323f;
}}

/* ── Form Controls & Inputs ─────────────────────────────────── */
QComboBox, QDoubleSpinBox, QSpinBox, QLabel#HotkeyEditLabel {{
    background: {BG_INPUT};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_MD};
    padding: {PAD_INPUT};
    color: {TEXT_DEFAULT};
    min-width: 160px;
}}

QLabel#HotkeyEditLabel[recording="true"], QComboBox:focus, QDoubleSpinBox:focus,
QSpinBox:focus, QPushButton:focus, QCheckBox::indicator:focus {{
    border: 1px solid {ACCENT};
}}

QLabel#HotkeyEditLabel[recording="true"] {{
    background: {ACCENT_BG};
    color: {ACCENT};
}}

QPushButton:disabled, QComboBox:disabled, QSpinBox:disabled {{
    color: {TEXT_DISABLED};
    background: {BG_INPUT};
}}

QComboBox:hover, QDoubleSpinBox:hover, QSpinBox:hover {{
    border-color: {BORDER_HOVER};
}}


QComboBox::drop-down {{
    border: none;
    width: 28px;
}}

QComboBox QAbstractItemView {{
    background: {BG_INPUT};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_MD};
    color: {TEXT_DEFAULT};
    selection-background-color: {PRIMARY};
}}

QDoubleSpinBox::up-button, QDoubleSpinBox::down-button,
QSpinBox::up-button, QSpinBox::down-button {{
    background: transparent;
    border: none;
    width: 20px;
}}

QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover,
QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
    background: {BG_HOVER};
}}

QMenu {{
    background: {BG_SURFACE};
    border: 1px solid {BORDER_DEFAULT};
    padding: 5px;
}}
QMenu::item {{ padding: 7px 24px; border-radius: {RADIUS_SM}; }}
QMenu::item:selected {{ background: {ACCENT_BG}; }}
QMenu::separator {{ height: 1px; background: {BORDER_DEFAULT}; margin: 4px; }}

QCheckBox {{
    spacing: 8px;
}}

QCheckBox::indicator {{
    width: 34px;
    height: 18px;
    border-radius: 10px;
    border: 1px solid {BORDER_DEFAULT};
    background: {BG_INPUT};
}}

QCheckBox::indicator:checked {{
    background: {PRIMARY};
    border-color: {PRIMARY};
}}

QProgressBar {{
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_MD};
    background: {BG_PROGRESS};
    text-align: center;
    min-height: 18px;
}}

QProgressBar::chunk {{
    background: {PRIMARY};
    border-radius: 7px;
}}

QSlider::groove:horizontal {{
    height: 6px;
    background: {BG_PROGRESS};
    border-radius: 3px;
}}

QSlider::sub-page:horizontal {{
    background: {PRIMARY};
    border-radius: 3px;
}}

QSlider::handle:horizontal {{
    background: {TEXT_PRIMARY};
    border: 2px solid {PRIMARY};
    width: 16px;
    margin-top: -6px;
    margin-bottom: -6px;
    border-radius: {RADIUS_MD};
}}

QSlider::handle:horizontal:hover {{
    background: {ACCENT};
    border-color: {ACCENT};
}}

/* ── Badges, Indicators & Toasts ────────────────────────────── */
QLabel#ToastMessage {{
    background-color: {BG_TOAST};
    border: 1px solid {PRIMARY};
    color: {TEXT_PRIMARY};
    border-radius: {RADIUS_LG};
    padding: {PAD_BTN};
    font-weight: 600;
}}

QFrame#GuardStatusIndicator {{
    border-top: 1px solid {BORDER_DEFAULT};
    border-bottom: 1px solid {BORDER_DEFAULT};
}}

QLabel#GuardDot, QLabel#StatusIndicatorDot {{ font-size: 8pt; }}
QLabel#GuardDot[active="true"], QLabel#StatusIndicatorDot[active="true"]   {{ color: {SUCCESS}; }}
QLabel#GuardDot[active="false"], QLabel#StatusIndicatorDot[active="false"] {{ color: {TEXT_DISABLED}; }}

QLabel#GuardStatusText {{ font-size: 9pt; font-weight: 600; }}
QLabel#GuardStatusText[active="true"]  {{ color: {SUCCESS}; }}
QLabel#GuardStatusText[active="false"] {{ color: {TEXT_MUTED}; }}

QLabel#StatusIndicatorText {{ font-size: 11pt; font-weight: 600; color: {TEXT_PRIMARY}; }}
QLabel#StatusIndicatorHint {{ font-size: 9pt; color: {TEXT_MUTED}; }}

/* ── About Dialog ───────────────────────────────────────────── */
QLabel#AboutFieldValue {{ color: {TEXT_DEFAULT}; font-size: 9pt; font-weight: 600; }}
QLabel#AboutVersionBadge {{
    background: {PRIMARY};
    color: {TEXT_PRIMARY};
    border-radius: {RADIUS_SM};
    padding: 2px 8px;
    font-size: 8pt;
    font-weight: 700;
}}

/* ── Timer & Countdown Lock ─────────────────────────────────── */
QFrame#TimerWarningBox {{
    background: #30291f;
    border: 1px solid #55432c;
    border-radius: {RADIUS_MD};
}}

QLabel#TimerWarningTitle {{
    color: #ffcb82;
    font-weight: 600;
}}

QFrame#TimerDisplayBox {{
    background: {DANGER_BG};
    border: 1px solid {DANGER};
    border-radius: 12px;
}}

QLabel#TimerCountdown {{
    color: {DANGER};
    font-size: 24pt;
    font-weight: 800;
    font-family: "Consolas", "Courier New", monospace;
}}

QLabel#TimerInfoText {{
    color: {DANGER};
    font-size: 11pt;
    font-weight: 700;
}}

QLabel#TimerWarningText {{
    color: {TEXT_DEFAULT};
    font-size: 9pt;
}}
"""


# Expose resolved style for application use
APP_STYLE = generate_style()
