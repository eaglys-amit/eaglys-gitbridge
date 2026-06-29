"""Main application window."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from ..core import config
from ..core.transfer import TransferRequest, TransferWorker, steps_for
from ..core.util import repo_name_from_url
from . import style
from .steps import StepsPanel


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Eaglys GitBridge")
        self.setMinimumSize(900, 700)
        self.resize(980, 820)
        self.setStyleSheet(style.STYLESHEET)
        self._worker: TransferWorker | None = None

        self._build_ui()
        self._load_saved()

    # --- UI construction ------------------------------------------------

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        root.addWidget(self._build_header())

        # Top section: two panels — left (Source+Destination), right (Progress+Tokens)
        top = QHBoxLayout()
        top.setSpacing(16)
        top.addLayout(self._build_form_panel(), 1)
        top.addLayout(self._build_status_panel(), 1)
        root.addLayout(top)

        # Middle section: full-width actions panel
        root.addWidget(self._build_actions_panel())

        # Bottom section: full-width log viewer
        root.addWidget(self._build_log_panel(), 1)

    def _build_header(self) -> QWidget:
        header = QWidget()
        row = QHBoxLayout(header)
        row.setContentsMargins(2, 0, 2, 0)
        row.setSpacing(12)

        # Left: app title + tagline
        left = QVBoxLayout()
        left.setSpacing(2)
        title = QLabel("Eaglys GitBridge")
        title.setStyleSheet("font-size: 22px; font-weight: 700;")
        subtitle = QLabel(
            "GitLab → GitHub · mirror full history, every branch and all tags — safely."
        )
        subtitle.setStyleSheet(f"color: {style.MUTED}; font-size: 12px;")
        left.addWidget(title)
        left.addWidget(subtitle)
        row.addLayout(left)

        row.addStretch(1)

        # Right: developer / authorship info
        dev = QLabel(
            "<div style='font-weight:600;'>Hasan Amit</div>"
            f"<div style='color:{style.MUTED}; font-size:11px;'>Principal Engineer</div>"
            f"<div style='color:{style.MUTED}; font-size:11px;'>Eaglys Inc</div>"
        )
        dev.setAlignment(Qt.AlignRight | Qt.AlignTop)
        row.addWidget(dev, 0, Qt.AlignTop)
        return header

    def _caption(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(f"color:{style.MUTED}; font-size:11px; font-weight:600;")
        return lbl

    def _build_form_panel(self) -> QVBoxLayout:
        """Left panel of the top section: Source + Destination."""
        col = QVBoxLayout()
        col.setSpacing(14)

        # Source group — repo URL spans the full card width
        src_group = QGroupBox("Source — GitLab")
        src_lay = QVBoxLayout(src_group)
        src_lay.setSpacing(6)
        self.gitlab_url = QLineEdit()
        self.gitlab_url.setPlaceholderText("https://gitlab.com/group/project.git")
        self.gitlab_url.editingFinished.connect(self._autofill_repo_name)
        src_lay.addWidget(self._caption("Repo URL"))
        src_lay.addWidget(self.gitlab_url)
        col.addWidget(src_group)

        # Destination group — labels above full-width, left-aligned fields
        dst_group = QGroupBox("Destination — GitHub")
        dst_lay = QVBoxLayout(dst_group)
        dst_lay.setSpacing(10)

        self.github_owner = QLineEdit()
        self.github_owner.setPlaceholderText("user or org name")
        self.owner_user = QRadioButton("User")
        self.owner_org = QRadioButton("Org")
        self.owner_user.setChecked(True)
        owner_kind = QButtonGroup(self)
        owner_kind.addButton(self.owner_user)
        owner_kind.addButton(self.owner_org)
        owner_row = QHBoxLayout()
        owner_row.setSpacing(8)
        owner_row.addWidget(self.github_owner, 1)
        owner_row.addWidget(self.owner_user)
        owner_row.addWidget(self.owner_org)

        dst_lay.addWidget(self._caption("Owner"))
        dst_lay.addLayout(owner_row)

        self.github_repo = QLineEdit()
        self.github_repo.setPlaceholderText("repository name")
        dst_lay.addWidget(self._caption("Repo name"))
        dst_lay.addWidget(self.github_repo)

        self.visibility = QComboBox()
        self.visibility.addItems(["Private", "Public"])
        dst_lay.addWidget(self._caption("Visibility"))
        dst_lay.addWidget(self.visibility)
        col.addWidget(dst_group)

        col.addStretch(1)
        return col

    def _build_status_panel(self) -> QVBoxLayout:
        """Right panel of the top section: Progress + Access Token Status."""
        col = QVBoxLayout()
        col.setSpacing(14)

        # Progress card
        steps_group = QGroupBox("Progress")
        steps_lay = QVBoxLayout(steps_group)
        steps_lay.setSpacing(8)
        self.steps = StepsPanel()
        self.steps.set_steps(steps_for(validate_only=False))
        steps_lay.addWidget(self.steps)

        self.status = QLabel("Ready.")
        self.status.setWordWrap(True)
        self.status.setStyleSheet(f"color: {style.MUTED};")
        steps_lay.addWidget(self.status)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)  # indeterminate
        self.progress.setTextVisible(False)
        self.progress.setVisible(False)
        steps_lay.addWidget(self.progress)
        col.addWidget(steps_group, 1)

        # Access token status card
        col.addWidget(self._build_token_card())
        return col

    def _build_actions_panel(self) -> QWidget:
        """Middle section: full-width panel with the action buttons."""
        panel = QFrame()
        panel.setStyleSheet(
            f"QFrame {{ background:{style.CARD}; border:1px solid {style.CARD_BORDER};"
            f" border-radius:12px; }}"
        )
        row = QHBoxLayout(panel)
        row.setContentsMargins(14, 12, 14, 12)
        row.setSpacing(10)
        self.validate_btn = QPushButton("Validate")
        self.transfer_btn = QPushButton("Transfer")
        self.transfer_btn.setObjectName("primary")
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("danger")
        self.cancel_btn.setEnabled(False)
        self.transfer_btn.setDefault(True)
        self.validate_btn.clicked.connect(lambda: self._start(validate_only=True))
        self.transfer_btn.clicked.connect(lambda: self._start(validate_only=False))
        self.cancel_btn.clicked.connect(self._cancel)
        row.addWidget(self.validate_btn)
        row.addWidget(self.transfer_btn)
        row.addStretch(1)
        row.addWidget(self.cancel_btn)
        return panel

    def _build_log_panel(self) -> QWidget:
        """Bottom section: full-width log viewer."""
        log_group = QGroupBox("Log")
        log_lay = QVBoxLayout(log_group)
        self.logview = QPlainTextEdit()
        self.logview.setReadOnly(True)
        self.logview.setFont(QFont("Menlo", 11))
        self.logview.setFrameShape(QFrame.NoFrame)
        self.logview.setMinimumHeight(120)
        log_lay.addWidget(self.logview)
        return log_group

    # --- persistence ----------------------------------------------------

    def _load_saved(self) -> None:
        s = config.load_settings()
        self.gitlab_url.setText(s.gitlab_url)
        self.github_owner.setText(s.github_owner)
        self.github_repo.setText(s.github_repo)
        self.owner_org.setChecked(s.is_org)
        self.owner_user.setChecked(not s.is_org)
        self.visibility.setCurrentText("Private" if s.private else "Public")

    def _persist(self) -> None:
        s = config.Settings(
            gitlab_url=self.gitlab_url.text().strip(),
            github_owner=self.github_owner.text().strip(),
            github_repo=self.github_repo.text().strip(),
            is_org=self.owner_org.isChecked(),
            private=self.visibility.currentText() == "Private",
        )
        config.save_settings(s)

    # --- helpers --------------------------------------------------------

    _PROVIDERS = (("gitlab", "GitLab"), ("github", "GitHub"))

    def _build_token_card(self) -> QWidget:
        card = QGroupBox("Access Token Status")
        self._token_card_body = QHBoxLayout(card)
        self._token_card_body.setSpacing(12)
        self._token_edits: dict[str, QLineEdit] = {}
        self._token_status_labels: dict[str, QLabel] = {}
        # Start in view mode only if both tokens are already saved.
        both_saved = all(config.stored_token(p) for p, _ in self._PROVIDERS)
        self._token_editing = not both_saved
        self._render_token_card()
        return card

    @staticmethod
    def _clear_layout(layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)  # remove from display immediately
                w.deleteLater()
            elif item.layout() is not None:
                MainWindow._clear_layout(item.layout())
                item.layout().deleteLater()

    def _render_token_card(self) -> None:
        self._clear_layout(self._token_card_body)
        self._token_edits.clear()
        self._token_status_labels.clear()
        if self._token_editing:
            self._render_token_edit()
        else:
            self._render_token_view()

    def _render_token_edit(self) -> None:
        for provider, title in self._PROVIDERS:
            cell = QWidget()
            lay = QVBoxLayout(cell)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(4)
            head = QHBoxLayout()
            head.setContentsMargins(0, 0, 0, 0)
            head.addWidget(self._caption(title))
            head.addStretch(1)
            status = QLabel()
            status.setStyleSheet("font-size:11px;")
            head.addWidget(status)
            lay.addLayout(head)
            edit = QLineEdit()
            edit.setEchoMode(QLineEdit.Password)
            edit.setPlaceholderText(f"{title} access token")
            edit.setText(config.stored_token(provider))
            edit.textChanged.connect(self._refresh_token_status)
            lay.addWidget(edit)
            self._token_edits[provider] = edit
            self._token_status_labels[provider] = status
            self._token_card_body.addWidget(cell, 1)

        self.token_action_btn = QPushButton("Save to Keychain")
        self.token_action_btn.clicked.connect(self._save_tokens)
        if not config.keyring_available():
            self.token_action_btn.setEnabled(False)
            self.token_action_btn.setToolTip("No OS keyring available on this system.")
        self._token_card_body.addWidget(self.token_action_btn, 0, Qt.AlignBottom)
        self._refresh_token_status()

    def _render_token_view(self) -> None:
        for provider, title in self._PROVIDERS:
            cell = QWidget()
            lay = QVBoxLayout(cell)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(4)
            lay.addWidget(self._caption(title))
            present = bool(config.stored_token(provider))
            badge = QLabel()
            if present:
                badge.setText(f"<span style='color:{style.SUCCESS};'>✓ Available</span>")
            else:
                badge.setText(f"<span style='color:{style.MUTED};'>○ Not set</span>")
            badge.setStyleSheet(
                f"background:{style.INPUT_BG}; border:1px solid {style.INPUT_BORDER};"
                f"border-radius:8px; padding:9px 11px;"
            )
            lay.addWidget(badge)
            self._token_card_body.addWidget(cell, 1)

        self.token_action_btn = QPushButton("Update")
        self.token_action_btn.clicked.connect(self._edit_tokens)
        self._token_card_body.addWidget(self.token_action_btn, 0, Qt.AlignBottom)

    def _edit_tokens(self) -> None:
        self._token_editing = True
        self._render_token_card()

    def _save_tokens(self) -> None:
        ok = True
        for provider, edit in self._token_edits.items():
            ok = config.save_token(provider, edit.text().strip()) and ok
        if not ok:
            QMessageBox.warning(
                self, "Save failed", "Could not store tokens in the OS keyring."
            )
            return
        # Switch to view mode once both tokens are stored.
        self._token_editing = not all(
            config.stored_token(p) for p, _ in self._PROVIDERS
        )
        self._render_token_card()
        self.status.setText("Tokens saved to the OS keychain.")
        self.status.setStyleSheet(f"color: {style.SUCCESS};")

    def _token_value(self, provider: str) -> str:
        """Current token: from the edit field if editing, else from the keyring."""
        edit = self._token_edits.get(provider)
        return edit.text().strip() if edit is not None else config.stored_token(provider)

    def _refresh_token_status(self) -> None:
        for provider, label in self._token_status_labels.items():
            present = bool(self._token_edits[provider].text().strip())
            if present:
                label.setText(f"<span style='color:{style.SUCCESS};'>✓ Set</span>")
            else:
                label.setText(f"<span style='color:{style.MUTED};'>○ Not set</span>")

    def _autofill_repo_name(self) -> None:
        if not self.github_repo.text().strip():
            name = repo_name_from_url(self.gitlab_url.text())
            if name:
                self.github_repo.setText(name)

    def _append_log(self, text: str) -> None:
        self.logview.appendPlainText(text)
        sb = self.logview.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _build_request(self, validate_only: bool) -> TransferRequest | None:
        self._refresh_token_status()
        url = self.gitlab_url.text().strip()
        owner = self.github_owner.text().strip()
        repo = self.github_repo.text().strip()
        gitlab_tok = self._token_value("gitlab")
        github_tok = self._token_value("github")
        missing = []
        if not url:
            missing.append("GitLab repo URL")
        if not owner:
            missing.append("GitHub owner")
        if not repo:
            missing.append("GitHub repo name")
        if not gitlab_tok:
            missing.append("GitLab access token")
        if not github_tok:
            missing.append("GitHub access token")
        if missing:
            QMessageBox.warning(
                self, "Missing fields", "Please provide:\n• " + "\n• ".join(missing)
            )
            return None
        return TransferRequest(
            gitlab_url=url,
            gitlab_token=gitlab_tok,
            github_owner=owner,
            github_repo=repo,
            github_token=github_tok,
            is_org=self.owner_org.isChecked(),
            private=self.visibility.currentText() == "Private",
            validate_only=validate_only,
        )

    # --- run control ----------------------------------------------------

    def _start(self, validate_only: bool) -> None:
        if self._worker is not None:
            return
        req = self._build_request(validate_only)
        if req is None:
            return

        if not validate_only:
            confirm = QMessageBox.question(
                self,
                "Confirm transfer",
                f"Mirror all branches, tags and history from\n\n"
                f"  {req.gitlab_url}\n\nto\n\n"
                f"  github.com/{req.github_owner}/{req.github_repo}\n\n"
                f"The GitHub repo will be created if it doesn't exist. Proceed?",
            )
            if confirm != QMessageBox.Yes:
                return

        self._persist()
        self.logview.clear()
        self.steps.set_steps(steps_for(validate_only))
        self.status.setStyleSheet(f"color: {style.MUTED};")
        self._set_running(True)

        self._worker = TransferWorker(req)
        self._worker.log.connect(self._append_log)
        self._worker.progress.connect(self.status.setText)
        self._worker.step.connect(self.steps.set_status)
        self._worker.finished_signal.connect(self._on_finished)
        self._worker.start()

    def _cancel(self) -> None:
        if self._worker:
            self.status.setText("Cancelling…")
            self._worker.cancel()

    def _on_finished(self, success: bool, message: str) -> None:
        self._set_running(False)
        self.steps.stop_animation()
        self.status.setText(message)
        self.status.setStyleSheet(
            f"color: {style.SUCCESS if success else style.DANGER}; font-weight:600;"
        )
        worker = self._worker
        self._worker = None
        if worker:
            worker.wait(2000)
        if success:
            QMessageBox.information(self, "Success", message)
        else:
            QMessageBox.critical(self, "Failed", message)

    def _set_running(self, running: bool) -> None:
        self.validate_btn.setEnabled(not running)
        self.transfer_btn.setEnabled(not running)
        self.cancel_btn.setEnabled(running)
        self.progress.setVisible(running)
        for w in (
            self.gitlab_url,
            self.github_owner,
            self.github_repo,
            self.visibility,
            self.owner_user,
            self.owner_org,
            *self._token_edits.values(),
        ):
            w.setEnabled(not running)
        editing = self._token_editing
        self.token_action_btn.setEnabled(
            not running and (not editing or config.keyring_available())
        )

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        if self._worker is not None:
            self._worker.cancel()
            self._worker.wait(3000)
        event.accept()
