from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QCursor, QDesktopServices
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QWidget,
    QPushButton,
)

from useful_utilities_collection.core.build_info import get_build_info
from useful_utilities_collection.core.translation import t
from useful_utilities_collection.ui.components import BasePage, Panel, label


class AboutPage(BasePage):
    def __init__(self, context):
        super().__init__(context, "about")
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)

        self.build_info = get_build_info()

        root = self.content
        self.version_badge = label("AboutVersionBadge")
        self.title_row.addWidget(self.version_badge)

        # ── Open-source highlight card ────────────────────────────────
        oss_card = Panel()
        oss_layout = oss_card.body

        self.oss_title = label("SectionTitle")

        self.oss_body = label("MutedText", wrap=True)

        self.github_button = QPushButton()
        self.github_button.setObjectName("PrimaryButton")
        self.github_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.github_button.clicked.connect(self._open_repository)

        oss_layout.addWidget(self.oss_title)
        oss_layout.addWidget(self.oss_body)
        oss_layout.addWidget(self.github_button, 0, Qt.AlignLeft)

        # ── Build details card ─────────────────────────────────────────
        details_card = Panel()
        details_layout = details_card.body

        self.details_title = label("SectionTitle")
        details_layout.addWidget(self.details_title)

        self._rows: dict[str, QLabel] = {}
        self._labels: dict[str, QLabel] = {}
        for key in (
            "about.field_author",
            "about.field_build_time",
            "about.field_build_source",
            "about.field_license",
            "about.field_internal_name",
            "about.field_original_filename",
            "about.field_python",
            "about.field_platform",
        ):
            details_layout.addWidget(self._build_row(key))

        self.copyright_label = label("AboutCopyright", wrap=True)

        root.addWidget(oss_card)
        root.addWidget(details_card)
        root.addWidget(self.copyright_label)
        root.addStretch()

        self.context.state_changed.connect(self.refresh)

        self.refresh()

    def _build_row(self, key: str) -> QWidget:
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)

        label = QLabel(t(key))
        label.setObjectName("AboutFieldLabel")
        label.setMinimumWidth(150)

        value = QLabel("—")
        value.setObjectName("AboutFieldValue")
        value.setTextInteractionFlags(Qt.TextSelectableByMouse)

        row.addWidget(label)
        row.addStretch()
        row.addWidget(value)

        container = QWidget()
        container.setLayout(row)

        self._rows[key] = value
        self._labels[key] = label
        return container

    def _open_repository(self) -> None:
        if self._repository_url:
            QDesktopServices.openUrl(QUrl(self._repository_url))

    def refresh(self) -> None:
        info = self.build_info
        self._repository_url = info.get("repository_url", "")


        self.version_badge.setText(t("about.version_badge", version=info["version"]))

        self.oss_title.setText(t("about.oss_title"))
        self.oss_body.setText(t("about.oss_body"))
        self.github_button.setText(t("about.github_button"))

        self.details_title.setText(t("about.section_build_info"))

        for key, field_label in self._labels.items():
            field_label.setText(t(key))
            field = key.removeprefix("about.field_")
            if field == "build_source":
                value = t("about.compiled" if info["frozen"] else "about.source")
            else:
                value = info["python_version" if field == "python" else field]
            self._rows[key].setText(value)

        self.copyright_label.setText(t("about.copyright", copyright=info["copyright"]))
