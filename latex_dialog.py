# -*- coding: utf-8 -*-
"""Boîte « Personnaliser l'édition imprimée » : les réglages de
``latex_options`` en onglets (menus, cases à cocher, champs), avec un exemple
qui suit chaque changement. Elle ne montre ni nom de paramètre, ni XSLT, ni
LaTeX."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QGroupBox, QLabel, QLineEdit,
    QPlainTextEdit, QScrollArea, QSpinBox, QTabWidget, QTextBrowser, QVBoxLayout, QWidget,
)

from app_context import tr as _t
from latex_options import (
    KEY, WORDS, from_pdf, groups, help_key, options, page_format, sample_html, to_params, valid, values,
)


def word(key, **fields):
    """Un texte du formulaire (``latex_options.WORDS``), traduit s'il l'est."""
    return _t(KEY + key, default=WORDS[key], **fields)


class LatexOptionsDialog(QDialog):
    """Les réglages de l'édition imprimée d'un scénario.

    ``params`` : les paramètres du scénario ; ``params()`` rend les nouveaux.
    ``lists`` : menus de paramètres qui dépendent du projet, sous la forme
    ``{paramètre: (libellé, aide, menu)}`` (le témoin de base, la langue),
    placés en tête de l'onglet Texte. ``witnesses`` : les témoins du projet,
    (identifiant, sigle), pour les réglages ``witness``. ``indesign`` : les
    réglages de l'édition pour InDesign ; ``pdf`` : le scénario PDF du projet,
    dont « Reprendre les réglages du PDF » copie les choix."""

    def __init__(self, params=(), lists=None, parent=None, witnesses=(), indesign=False, pdf=None):
        super().__init__(parent)
        self._indesign = indesign
        self.options = options(indesign)
        self.setWindowTitle(word("title.indesign" if indesign else "title"))
        self.resize(760, 720)
        self._params = tuple(params)
        self._lists = dict(lists or {})
        self._witnesses = tuple(witnesses)
        self.fields = {}
        self._labels = {}
        root = QVBoxLayout(self)
        self.tabs = QTabWidget(self)
        for group in groups(indesign):
            page = QWidget()
            form = QFormLayout(page)
            if group.key == "text":
                for label, tip, combo in self._lists.values():
                    combo.setToolTip(tip)
                    form.addRow(label, combo)
            for option in group.options:
                self._add_field(form, option)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QScrollArea.Shape.NoFrame)
            scroll.setWidget(page)
            self.tabs.addTab(scroll, _t(f"{KEY}group.{group.key}", default=group.label))
        root.addWidget(self.tabs, 3)
        box = QGroupBox(word("sample"), self)
        self.sample = QTextBrowser(box)
        serif = self.sample.font()
        serif.setFamilies(["Libertinus Serif", "Times New Roman", "Times", "Liberation Serif"])
        serif.setPointSizeF(serif.pointSizeF() * 1.2)
        self.sample.setFont(serif)
        QVBoxLayout(box).addWidget(self.sample)
        root.addWidget(box, 2)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
                                   parent=self)
        self.reset_button = buttons.addButton(word("reset"), QDialogButtonBox.ButtonRole.ResetRole)
        self.reset_button.clicked.connect(self.reset)
        self.pdf_button = None
        if pdf is not None:
            self.pdf_button = buttons.addButton(word("from_pdf"), QDialogButtonBox.ButtonRole.ResetRole)
            self.pdf_button.setToolTip(word("from_pdf.tip", name=pdf.name))
            self.pdf_button.clicked.connect(lambda: self.take_from_pdf(pdf.params))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)
        self.set_values(values(self._params, indesign))

    def _add_field(self, form, option):
        key = KEY + option.name
        label = _t(key, default=option.label)
        if option.kind == "bool":
            field = QCheckBox(label, self)
            field.toggled.connect(self._changed)
            form.addRow(field)
        else:
            if option.kind in ("choice", "editable", "witness"):
                field = QComboBox(self)
                for value, text in option.choices:
                    field.addItem(_t(f"{key}.{value}", default=text), value)
                if option.kind == "witness":
                    for witness, siglum in self._witnesses:
                        field.addItem(siglum, witness)
                if option.kind == "editable":
                    field.setEditable(True)
                    field.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
                    field.editTextChanged.connect(self._changed)
                field.currentIndexChanged.connect(self._changed)
            elif option.kind == "text":
                field = QLineEdit(self)
                field.textChanged.connect(self._changed)
            elif option.kind == "code":
                field = QPlainTextEdit(self)
                font = QFont("Consolas", 10)
                font.setStyleHint(QFont.StyleHint.Monospace)
                field.setFont(font)
                field.setMinimumHeight(180)
                field.setTabChangesFocus(True)
                field.textChanged.connect(self._changed)
            else:
                field = QSpinBox(self) if option.kind == "int" else QDoubleSpinBox(self)
                if option.kind == "int":
                    field.setRange(int(option.minimum), int(option.maximum))
                else:
                    field.setDecimals(2 if option.step < 1 else 1)
                    field.setRange(option.minimum, option.maximum)
                    field.setSingleStep(option.step)
                field.setSuffix(_t(f"{key}.unit", default=option.unit) if option.unit else "")
                if option.zero:
                    field.setSpecialValueText(_t(f"{key}.zero", default=option.zero))
                field.valueChanged.connect(self._changed)
            self._labels[option.name] = QLabel(label, self)
            self._labels[option.name].setBuddy(field)
            if option.kind == "code":                       # sur toute la largeur
                form.addRow(self._labels[option.name])
                form.addRow(field)
            else:
                form.addRow(self._labels[option.name], field)
        if option.help:
            # Écrite sous le champ : une bulle ne se voit que si on la cherche.
            note = QLabel(_t(help_key(option, self._indesign), default=option.help), self)
            note.setTextFormat(Qt.TextFormat.PlainText)
            small = note.font()
            small.setPointSizeF(small.pointSizeF() * 0.9)
            small.setItalic(True)
            note.setFont(small)
            if option.kind == "code":
                note.setWordWrap(True)
                form.addRow(note)
            else:
                form.addRow("", note)
        self.fields[option.name] = field

    def _value(self, name):
        option, field = self.options[name], self.fields[name]
        if option.kind == "bool":
            return "true" if field.isChecked() else "false"
        if option.kind in ("choice", "witness"):
            return field.currentData()
        if option.kind == "editable":
            text = field.currentText()
            index = field.findText(text)
            if index >= 0:
                return field.itemData(index)
            return page_format(text) if name == "format-page" else text.strip()
        if option.kind == "text":
            return field.text().strip()
        if option.kind == "code":
            return field.toPlainText().strip()
        return str(field.value()) if option.kind == "int" else f"{field.value():.2f}".rstrip("0").rstrip(".")

    def values(self):
        """La valeur de chaque réglage ; un format de papier illisible ou une
        police vide vaut le défaut."""
        found = {}
        for name, option in self.options.items():
            value = self._value(name)
            usable = valid(option, value) and not (option.kind == "editable" and not value)
            found[name] = value if usable else option.default
        return found

    def set_values(self, chosen):
        """Remplit le formulaire."""
        for name, option in self.options.items():
            field, value = self.fields[name], chosen[name]
            field.blockSignals(True)
            if option.kind == "bool":
                field.setChecked(value == "true")
            elif option.kind in ("choice", "editable", "witness"):
                index = field.findData(value)
                if index < 0 and option.kind == "witness":      # témoin inconnu du projet : gardé
                    field.addItem(value, value)
                    index = field.count() - 1
                field.setCurrentIndex(index)
                if index < 0:
                    field.setEditText(value)
            elif option.kind == "text":
                field.setText(value)
            elif option.kind == "code":
                field.setPlainText(value)
            else:
                field.setValue(int(value) if option.kind == "int" else float(value))
            field.blockSignals(False)
        self._changed()

    def reset(self):
        """« Valeurs par défaut » ; ce qui est écrit à la main (``code``) reste."""
        written = {name: self._value(name) for name, option in self.options.items() if option.kind == "code"}
        self.set_values({**values((), self._indesign), **written})

    def take_from_pdf(self, params):
        """« Reprendre les réglages du PDF » : les siens, et les menus du projet."""
        given = dict(params)
        for name, (_label, _tip, combo) in self._lists.items():
            index = combo.findData(given.get(name))
            if index >= 0:
                combo.setCurrentIndex(index)
        self.set_values(from_pdf(params, self.values()))

    def _changed(self, *_args):
        chosen = self.values()
        for name, option in self.options.items():
            if option.needs is not None:
                active = chosen[option.needs[0]] in option.needs[1]
                self.fields[name].setEnabled(active)
                if name in self._labels:
                    self._labels[name].setEnabled(active)
        self.sample.setHtml(sample_html({**values(()), **chosen}))

    def params(self):
        """Les paramètres du scénario, avec les choix du formulaire."""
        lists = tuple((name, combo.currentData()) for name, (_label, _tip, combo) in self._lists.items())
        others = tuple(pair for pair in self._params if pair[0] not in self._lists)
        return to_params(self.values(), lists + others, self._indesign)
