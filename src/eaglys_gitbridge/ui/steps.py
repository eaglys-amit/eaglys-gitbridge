"""A vertical checklist that shows live step completion.

Each step shows a status glyph that updates in real time:
  pending  ○   running  (animated braille spinner)   done  ✓
  skipped  –   failed   ✗
"""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import style

_SPINNER = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]

_ICON = {
    "pending": ("○", style.MUTED),
    "done": ("✓", style.SUCCESS),
    "skipped": ("–", style.MUTED),
    "failed": ("✗", style.DANGER),
}


class _StepRow(QWidget):
    def __init__(self, label: str):
        super().__init__()
        self.status = "pending"
        self.setMinimumHeight(26)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 3, 0, 3)
        lay.setSpacing(10)
        self.icon = QLabel("○")
        self.icon.setFixedWidth(18)
        self.icon.setAlignment(Qt.AlignCenter)
        self.text = QLabel(label)
        lay.addWidget(self.icon)
        lay.addWidget(self.text, 1)
        self._apply()

    def set_status(self, status: str) -> None:
        self.status = status
        self._apply()

    def set_spinner(self, frame: str) -> None:
        self.icon.setText(frame)
        self.icon.setStyleSheet(f"color: {style.ACCENT}; font-weight: 700;")

    def _apply(self) -> None:
        if self.status == "running":
            self.text.setStyleSheet(f"color: {style.TEXT}; font-weight: 600;")
            self.icon.setStyleSheet(f"color: {style.ACCENT}; font-weight: 700;")
            return
        glyph, color = _ICON.get(self.status, _ICON["pending"])
        self.icon.setText(glyph)
        self.icon.setStyleSheet(f"color: {color}; font-weight: 700;")
        text_color = style.TEXT if self.status in ("done", "failed") else style.MUTED
        weight = "600" if self.status in ("running", "done") else "400"
        self.text.setStyleSheet(f"color: {text_color}; font-weight: {weight};")


class StepsPanel(QWidget):
    def __init__(self):
        super().__init__()
        self._rows: dict[str, _StepRow] = {}
        self._active: str | None = None
        self._frame = 0
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(2)
        self._layout.addStretch(1)

        self._timer = QTimer(self)
        self._timer.setInterval(80)
        self._timer.timeout.connect(self._tick)

    def set_steps(self, steps: list[tuple[str, str]]) -> None:
        """(Re)build the checklist from (id, label) pairs."""
        self._timer.stop()
        self._active = None
        for row in self._rows.values():
            row.setParent(None)
            row.deleteLater()
        self._rows.clear()
        for step_id, label in steps:
            row = _StepRow(label)
            self._rows[step_id] = row
            self._layout.insertWidget(self._layout.count() - 1, row)

    def set_status(self, step_id: str, status: str) -> None:
        row = self._rows.get(step_id)
        if row is None:
            return
        row.set_status(status)
        if status == "running":
            self._active = step_id
            self._frame = 0
            if not self._timer.isActive():
                self._timer.start()
        elif step_id == self._active:
            self._active = None
            if not self._has_running():
                self._timer.stop()

    def stop_animation(self) -> None:
        self._timer.stop()
        self._active = None

    def _has_running(self) -> bool:
        return any(r.status == "running" for r in self._rows.values())

    def _tick(self) -> None:
        if not self._active:
            self._timer.stop()
            return
        row = self._rows.get(self._active)
        if row and row.status == "running":
            self._frame = (self._frame + 1) % len(_SPINNER)
            row.set_spinner(_SPINNER[self._frame])
