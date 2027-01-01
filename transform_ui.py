# -*- coding: utf-8 -*-
"""Fichier ▸ « Scénarios de transformation… » (V0.9.2.0) : la liste des
scénarios du projet, enregistrés dans project.xml (``<transformations>``),
et des scénarios prédéfinis fournis par Varians, que « Dupliquer… » copie
dans le projet pour les adapter ; la boîte d'un scénario ; le bouton
« Transformer ▾ » et l'exécution d'un scénario.

« Ouvrir la feuille » (V0.9.2.1) affiche la feuille d'un scénario du projet
comme un document du projet. Une feuille de Varians (``${varians}/…``) est
d'abord copiée dans ``xslt/`` ; une feuille hors du projet peut l'être (ou
s'ouvrir sur place) ; le scénario emploie alors la copie.

Les chemins d'un scénario sont écrits relatifs au projet, ou ``${varians}/…``
pour une feuille de Varians (``xslt_scenarios.scenario_path``). Les règles
(sources, garde-fous du résultat) sont celles de ``xslt_scenarios``.
"""
from __future__ import annotations

import json
import re
import shutil
import tempfile
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView, QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
    QHBoxLayout, QHeaderView, QLineEdit, QMenu, QMessageBox, QProgressDialog, QPushButton, QRadioButton, QTableWidget,
    QTableWidgetItem, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)
import latex_install
import latex_install_ui
import xslt_packages
from app_context import _settings, current_i18n, tr as _t
from document_dialogs import free_path
from latex_dialog import LatexOptionsDialog, word as latex_word
from latex_editor import LatexWindowsMixin, scenario_latex, word as latex_editor_word
from latex_options import for_indesign, uses_options
from project_config import DocumentConfig, TransformScenario
from project_management import update_project_transformations
from tei_stylesheets_ui import TeiStylesheetsDialog
from transform_runner import TransformRunner
from xml_assembly import path_key
from xslt_engines import JOURNAL_CODES
from xslt_scenarios import (BOOLEAN_PARAMS, LANGUAGE, LANGUAGE_PARAM, NO_WITNESS, PIVOT, TEI_PREFIX, VARIANS_PREFIX,
                            WITNESS_PARAM, customization_name, customization_text, included_stylesheets,
                            predefined_scenarios, project_sources,
                            resolve_path, saxon_available, scenario_path, scenario_problems, scenario_request,
                            scenario_source, stylesheet_path, witness_choices)

# Problèmes qui empêchent d'enregistrer un scénario ; les autres (fichier
# absent, Saxon non installé…) sont signalés, et l'enregistrement reste possible.
_BLOCKING = {"no_xslt", "no_output", "no_file", "output_is_folder", "output_is_source", "css_overwrites_source"}


def problem_text(problem):
    """Message d'un problème de scénario (``scenario_problems``), dans la langue
    de l'interface (``transform.problem.<code>``)."""
    return _t(f"transform.problem.{problem.code}", detail=problem.detail)


def engine_label(engine):
    """Nom affiché du moteur : « XSLT 1.0 (lxml) », « XSLT 3.0 (Saxon) » ; un
    moteur inconnu, tel quel."""
    if engine in ("lxml", "saxon"):
        return _t(f"transform.engine.{engine}")
    return engine


def source_label(scenario):
    """Source du scénario, telle que la liste la montre : « Édition », « Document
    affiché », « Fichier : … » ; une source inconnue, telle quelle."""
    if scenario.source == "file":
        return _t("transform.source.file", file=scenario.file)
    if scenario.source in ("edition", "current"):
        return _t(f"transform.source.{scenario.source}")
    return scenario.source


def is_tei_scenario(scenario) -> bool:
    """Vrai pour un scénario des TEI Stylesheets (feuille ``${tei}/…``),
    rangé dans le sous-groupe « TEI Stylesheets » (V0.9.2.7)."""
    return scenario.xslt.startswith(TEI_PREFIX)


def predefined():
    """Scénarios prédéfinis, dans la langue de l'interface : leur nom, le
    titre du sommaire de l'aperçu et la langue des TEI Stylesheets."""
    i18n = current_i18n()
    return predefined_scenarios(lambda key: _t("preview.toc") if key == "toc" else _t(f"transform.predefined.{key}"),
                                i18n.language if i18n is not None else None)


def _select_value(combo, value):
    """*combo* sur *value* ; une valeur inconnue est ajoutée, gardée telle quelle."""
    if combo.findData(value) < 0:
        combo.addItem(value, value)
    combo.setCurrentIndex(combo.findData(value))
    return combo


def _widget_value(widget):
    """La valeur d'un paramètre choisie dans sa cellule : le menu des témoins
    (sa donnée) ou la case oui/non (``true``, ``false``)."""
    if isinstance(widget, QCheckBox):
        return "true" if widget.isChecked() else "false"
    return widget.currentData()


class _PathField(QWidget):
    """Chemin d'un scénario, tel qu'il est écrit ; « … » choisit un fichier."""

    def __init__(self, project, value="", caption="", save=False, file_filter="", parent=None):
        super().__init__(parent)
        self._project = project
        self._caption = caption
        self._save = save
        self._filter = file_filter
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.edit = QLineEdit(value, self)
        self.button = QPushButton("…", self)
        self.button.setMaximumWidth(34)
        self.button.clicked.connect(self.browse)
        layout.addWidget(self.edit, 1)
        layout.addWidget(self.button)

    def text(self):
        """Chemin écrit dans le champ, sans les espaces autour."""
        return self.edit.text().strip()

    def browse(self):
        """Bouton « … » : choisit un fichier (à ouvrir, ou à enregistrer pour un
        résultat), en partant du chemin du champ ou du dossier du projet, et
        l'écrit comme dans un scénario (``scenario_path``) ; ``textEdited`` est
        émis comme pour une saisie."""
        current = resolve_path(self._project, self.text())
        start = str(current if current is not None else self._project.root_dir)
        if self._save:
            value, _filter = QFileDialog.getSaveFileName(self, self._caption, start, self._filter)
        else:
            value, _filter = QFileDialog.getOpenFileName(self, self._caption, start, self._filter)
        if value:
            self.edit.setText(scenario_path(self._project, value))
            self.edit.textEdited.emit(self.edit.text())


class ScenarioDialog(QDialog):
    """Boîte d'un scénario : nom, source, moteur, feuille XSLT, CSS, résultat,
    paramètres. Refuse un nom déjà pris (``taken``) ou un résultat qui
    remplacerait une source du projet ; signale les autres problèmes."""

    def __init__(self, scenario, project, taken=(), current=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_t("transform.scenario.title"))
        self.resize(720, 460)
        self._project = project
        self._taken = set(taken)
        self._current = current
        self._unknown_source = scenario.source if scenario.source not in ("edition", "current", "file") else None
        form = QFormLayout(self)

        self.name_edit = QLineEdit(scenario.name, self)
        form.addRow(_t("transform.scenario.name"), self.name_edit)

        source_row = QHBoxLayout()
        self.source_buttons = QButtonGroup(self)
        self.edition_radio = QRadioButton(_t("transform.source.edition"), self)
        self.current_radio = QRadioButton(_t("transform.source.current"), self)
        self.file_radio = QRadioButton(_t("transform.source.file_choice"), self)
        self.file_field = _PathField(project, scenario.file, _t("transform.browse.file"),
                                     file_filter="XML (*.xml);;*", parent=self)
        for button in (self.edition_radio, self.current_radio, self.file_radio):
            self.source_buttons.addButton(button)
            source_row.addWidget(button)
        source_row.addWidget(self.file_field, 1)
        {"edition": self.edition_radio, "current": self.current_radio,
         "file": self.file_radio}.get(scenario.source, QRadioButton()).setChecked(True)
        self.file_radio.toggled.connect(self.file_field.setEnabled)
        self.file_field.setEnabled(self.file_radio.isChecked())
        form.addRow(_t("transform.scenario.source"), source_row)

        self.engine_combo = QComboBox(self)
        self.engine_combo.addItem(_t("transform.engine.lxml"), "lxml")
        saxon = _t("transform.engine.saxon")
        self.engine_combo.addItem(saxon if saxon_available() else _t("transform.engine.missing", engine=saxon), "saxon")
        if self.engine_combo.findData(scenario.engine) < 0:          # moteur inconnu : gardé
            self.engine_combo.addItem(scenario.engine, scenario.engine)
        self.engine_combo.setCurrentIndex(self.engine_combo.findData(scenario.engine))
        form.addRow(_t("transform.scenario.engine"), self.engine_combo)
        # Format du résultat (V0.9.2.7, ``xslt_packages``) ; un format inconnu est gardé.
        self.package_combo = QComboBox(self)
        for package in ("none",) + xslt_packages.PACKAGES:
            self.package_combo.addItem(_t(f"transform.package.{package}"), "" if package == "none" else package)
        if self.package_combo.findData(scenario.package) < 0:
            self.package_combo.addItem(scenario.package, scenario.package)
        self.package_combo.setCurrentIndex(self.package_combo.findData(scenario.package))
        form.addRow(_t("transform.scenario.package"), self.package_combo)

        self.xslt_field = _PathField(project, scenario.xslt, _t("transform.browse.xslt"),
                                     file_filter="XSLT (*.xsl *.xslt);;*", parent=self)
        self.prepare_field = _PathField(project, scenario.prepare, _t("transform.browse.prepare"),
                                        file_filter="XSLT (*.xsl *.xslt);;*", parent=self)
        self.css_field = _PathField(project, scenario.css, _t("transform.browse.css"),
                                    file_filter="CSS (*.css);;*", parent=self)
        self.output_field = _PathField(project, scenario.output, _t("transform.browse.output"), save=True, parent=self)
        form.addRow(_t("transform.scenario.xslt"), self.xslt_field)
        form.addRow(_t("transform.scenario.prepare"), self.prepare_field)
        form.addRow(_t("transform.scenario.css"), self.css_field)
        form.addRow(_t("transform.scenario.output"), self.output_field)
        # Un nouveau scénario propose publications/<nom>.html, tant que le
        # résultat n'a pas été choisi.
        self._proposed_output = "" if not scenario.output else None
        self.name_edit.textChanged.connect(self._name_changed)

        self.params_table = QTableWidget(0, 2, self)
        self.params_table.setHorizontalHeaderLabels([_t("transform.param.name"), _t("transform.param.value")])
        self.params_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.params_table.verticalHeader().setVisible(False)
        self._witnesses = None
        for name, value in scenario.params:
            self.add_param_row(name, value)
        self.params_table.itemChanged.connect(self._param_changed)
        param_buttons = QHBoxLayout()
        self.add_param_btn = QPushButton(_t("transform.param.add"), self)
        self.remove_param_btn = QPushButton(_t("transform.param.remove"), self)
        self.add_param_btn.clicked.connect(lambda: self.add_param_row())
        self.remove_param_btn.clicked.connect(lambda: self.remove_param_row(self.params_table.currentRow()))
        param_buttons.addWidget(self.add_param_btn)
        param_buttons.addWidget(self.remove_param_btn)
        param_buttons.addStretch(1)
        # L'édition imprimée : ses paramètres dans un formulaire.
        self.customize_btn = QPushButton(latex_word("customize"), self)
        self.customize_btn.setToolTip(latex_word("customize.tip"))
        self.customize_btn.clicked.connect(self.customize)
        self.customize_btn.setVisible(uses_options(scenario.xslt))
        self.xslt_field.edit.textChanged.connect(lambda text: self.customize_btn.setVisible(uses_options(text.strip())))
        param_buttons.addWidget(self.customize_btn)
        params = QVBoxLayout()
        params.addWidget(self.params_table)
        params.addLayout(param_buttons)
        form.addRow(_t("transform.scenario.params"), params)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
                                   parent=self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self.ok_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
        # « Ouvrir la feuille » : enregistre le scénario, puis ouvre sa feuille.
        self.open_stylesheet_btn = buttons.addButton(_t("transform.open_stylesheet"),
                                                     QDialogButtonBox.ButtonRole.ActionRole)
        self.open_stylesheet_btn.setToolTip(_t("transform.open_stylesheet.tip"))
        self.open_stylesheet_btn.clicked.connect(self._accept_and_open)
        self.open_after = False
        form.addRow(buttons)
        for edit in (self.name_edit, self.xslt_field.edit, self.output_field.edit):
            edit.textChanged.connect(self._update_ok_button)
        self._update_ok_button()

    # --- Champs -----------------------------------------------------------------

    def _name_changed(self, name):
        if self._proposed_output is None or self.output_field.text() != self._proposed_output:
            self._proposed_output = None
            return
        safe = re.sub(r'[\\/:*?"<>|]', "_", name.strip())
        self._proposed_output = f"publications/{safe}.html" if safe else ""
        self.output_field.edit.setText(self._proposed_output)

    def _update_ok_button(self, *_args):
        complete = bool(self.name_edit.text().strip() and self.xslt_field.text() and self.output_field.text())
        self.ok_button.setEnabled(complete)
        self.open_stylesheet_btn.setEnabled(complete)

    def _accept_and_open(self):
        self.open_after = True
        self.accept()
        if self.result() != QDialog.DialogCode.Accepted:
            self.open_after = False

    def engine(self):
        """Moteur choisi : ``"lxml"``, ``"saxon"``, ou le moteur inconnu du
        scénario, gardé tel quel."""
        return self.engine_combo.currentData()

    def source(self):
        """Source choisie : ``"edition"``, ``"current"`` ou ``"file"`` ; tant
        qu'aucun bouton n'est coché, la source inconnue du scénario, gardée telle
        quelle (sinon ``"edition"``)."""
        for value, button in (("edition", self.edition_radio), ("current", self.current_radio),
                              ("file", self.file_radio)):
            if button.isChecked():
                return value
        return self._unknown_source or "edition"

    def add_param_row(self, name="", value=""):
        """Ajoute une ligne de paramètre en fin de tableau, et la choisit (vide pour
        « Ajouter un paramètre »). La valeur d'un paramètre connu (témoin,
        langue, oui/non) se choisit dans un menu ou une case
        (``_update_value_widget``)."""
        row = self.params_table.rowCount()
        self.params_table.insertRow(row)
        self.params_table.setItem(row, 0, QTableWidgetItem(name))
        self.params_table.setItem(row, 1, QTableWidgetItem(value))
        self._update_value_widget(row)
        self.params_table.setCurrentCell(row, 0)

    def _param_changed(self, item):
        if item.column() == 0:
            self._update_value_widget(item.row())

    def _update_value_widget(self, row):
        """La valeur de ``temoin-de-base`` se choisit dans une liste (V0.9.2.7) :
        le témoin pivot en tête (enregistré ``${pivot}``), les autres témoins,
        « aucun » ; sans valeur, le pivot ; une autre valeur est gardée telle
        quelle. Le menu garde la valeur : la cellule, dessous, reste vide (son
        texte se voyait à travers le menu sous Windows). Un paramètre oui/non
        de l'édition critique (``BOOLEAN_PARAMS``) valant true, false ou rien
        est une case à cocher, et ``langue`` se choisit dans la liste des
        langues, la langue de l'interface (``${langue}``) en tête (V0.9.3.1)."""
        name_item, value_item = self.params_table.item(row, 0), self.params_table.item(row, 1)
        if name_item is None or value_item is None:
            return
        widget = self.params_table.cellWidget(row, 1)
        name = name_item.text().strip()
        if name in (WITNESS_PARAM, LANGUAGE_PARAM):
            kind = name
        elif name in BOOLEAN_PARAMS and (isinstance(widget, QCheckBox)
                                         or value_item.text().strip() in ("", "true", "false")):
            kind = "boolean"
        else:
            kind = None
        if widget is not None and widget.property("param_kind") != kind:
            value_item.setText(_widget_value(widget))
            value_item.setFlags(value_item.flags() | Qt.ItemFlag.ItemIsEditable)
            self.params_table.removeCellWidget(row, 1)
            widget = None
        if kind is None or widget is not None:
            return
        if kind == "boolean":
            widget = QCheckBox(self.params_table)
            widget.setChecked(value_item.text().strip() == "true")
        elif kind == LANGUAGE_PARAM:
            widget = self._language_combo(value_item.text().strip())
        else:
            widget = self._witness_combo(value_item.text().strip())
        widget.setProperty("param_kind", kind)
        value_item.setText("")
        value_item.setFlags(value_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.params_table.setCellWidget(row, 1, widget)

    def _witness_combo(self, value):
        if self._witnesses is None:
            self._witnesses = witness_choices(self._project)
        pivot = self._project.base_witness
        # Sigles à l'écran, identifiants dans la valeur (V0.9.2.8.2).
        sigla = {w.id: w.display_siglum for w in self._project.witnesses}
        combo = QComboBox(self.params_table)
        for witness in self._witnesses:
            if witness == pivot:
                combo.addItem(_t("transform.param.pivot", witness=sigla.get(witness, witness)), PIVOT)
            else:
                combo.addItem(sigla.get(witness, witness), witness)
        combo.addItem(_t("transform.param.no_witness"), NO_WITNESS)
        if pivot and value in ("", pivot):                    # sans valeur : le pivot
            value = PIVOT
        return _select_value(combo, value)

    def _language_combo(self, value):
        combo = QComboBox(self.params_table)
        combo.addItem(_t("transform.param.interface_language"), LANGUAGE)
        i18n = current_i18n()
        for info in (i18n.available_languages() if i18n is not None else []):
            combo.addItem(info.label, info.code)
        return _select_value(combo, value or LANGUAGE)       # sans valeur : la langue de l'interface

    def remove_param_row(self, row):
        """« Retirer le paramètre » : retire la ligne ``row`` (la ligne courante) ;
        un rang hors du tableau est ignoré."""
        if 0 <= row < self.params_table.rowCount():
            self.params_table.removeRow(row)

    def customize(self, scenarios=None):
        """« Personnaliser… » : les réglages de l'édition imprimée, ou pour
        InDesign, puis le tableau des paramètres refait d'après eux.
        ``scenarios`` : ceux du projet, où chercher les réglages du PDF."""
        params = self.params()
        indesign = for_indesign(self.xslt_field.text())
        others = self._project.transformations if scenarios is None else scenarios
        pdf = next((s for s in others if uses_options(s.xslt) and not for_indesign(s.xslt)), None) if indesign else None
        given = dict(params)
        dialog = LatexOptionsDialog(params, {
            WITNESS_PARAM: (latex_word("base_text"), latex_word("base_text.help"),
                            self._witness_combo(given.get(WITNESS_PARAM, ""))),
            LANGUAGE_PARAM: (latex_word("language"), latex_word("language.help"),
                             self._language_combo(given.get(LANGUAGE_PARAM, "")))}, self,
            witnesses=[(w.id, w.display_siglum) for w in self._project.witnesses], indesign=indesign, pdf=pdf)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return False
        self.params_table.setRowCount(0)
        for name, value in dialog.params():
            self.add_param_row(name, value)
        return True

    def params(self):
        """Paramètres du tableau ; une ligne sans nom est ignorée, à nom égal
        la première est gardée."""
        params = {}
        for row in range(self.params_table.rowCount()):
            name_item, value_item = self.params_table.item(row, 0), self.params_table.item(row, 1)
            name = (name_item.text() if name_item else "").strip()
            widget = self.params_table.cellWidget(row, 1)
            if name and name not in params:
                params[name] = (_widget_value(widget) if widget is not None
                                else value_item.text() if value_item else "")
        return tuple(params.items())

    def scenario(self):
        """Le scénario que décrit la boîte (``TransformScenario``), sans
        vérification ; le fichier source n'est gardé que pour la source
        « Fichier »."""
        source = self.source()
        return TransformScenario(self.name_edit.text().strip(), self.xslt_field.text(), self.output_field.text(),
                                 source=source, file=self.file_field.text() if source == "file" else "",
                                 engine=self.engine(), css=self.css_field.text(), params=self.params(),
                                 package=self.package_combo.currentData(), prepare=self.prepare_field.text())

    def accept(self):
        scenario = self.scenario()
        if scenario.name in self._taken:
            QMessageBox.warning(self, self.windowTitle(), _t("transform.scenario.duplicate_name", name=scenario.name))
            return
        problems = [problem for problem in scenario_problems(scenario, self._project, self._current)
                    if problem.code != "no_current"]
        blocking = [problem for problem in problems if problem.code in _BLOCKING]
        if blocking:
            QMessageBox.warning(self, self.windowTitle(),
                                _t("transform.scenario.refused", problem=problem_text(blocking[0])))
            return
        if problems:
            answer = QMessageBox.question(
                self, self.windowTitle(),
                _t("transform.scenario.problems", problems="\n".join(problem_text(p) for p in problems)),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        super().accept()


class ScenarioListDialog(QDialog):
    """Scénarios du projet et scénarios prédéfinis.

    ``save(scenarios)`` enregistre les scénarios du projet après chaque ajout,
    modification ou suppression ; elle renvoie False en cas d'échec (la liste
    affichée n'est alors pas modifiée). ``current`` : le document affiché."""

    def __init__(self, project, scenarios, save, current=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_t("transform.title"))
        self.resize(860, 440)
        self._project = project
        self._scenarios = list(scenarios)
        self._predefined = list(predefined())
        self._save = save
        self._current = current
        root = QVBoxLayout(self)
        self.tree = QTreeWidget(self)
        self.tree.setColumnCount(4)
        self.tree.setHeaderLabels([_t("transform.column.name"), _t("transform.column.source"),
                                   _t("transform.column.engine"), _t("transform.column.problem")])
        self.tree.setRootIsDecorated(False)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tree.currentItemChanged.connect(self._update_buttons)
        self.tree.itemDoubleClicked.connect(lambda _item, _column: self.edit_scenario())
        # Les colonnes ne mesurent que les lignes visibles : un sous-groupe
        # déplié les fait mesurer de nouveau.
        self.tree.itemExpanded.connect(lambda _item: [self.tree.resizeColumnToContents(c) for c in range(4)])
        self.project_group = QTreeWidgetItem(self.tree, [_t("transform.group.project")])
        self.predefined_group = QTreeWidgetItem(self.tree, [_t("transform.group.predefined")])
        for group in (self.project_group, self.predefined_group):
            group.setFlags(Qt.ItemFlag.ItemIsEnabled)
            group.setFirstColumnSpanned(True)
            font = group.font(0)
            font.setBold(True)
            group.setFont(0, font)
        # Les scénarios des TEI Stylesheets, moins utiles pour une édition
        # critique : un sous-groupe replié (V0.9.2.7).
        self.tei_group = None
        self._tei_expanded = False
        root.addWidget(self.tree, 1)

        row = QHBoxLayout()
        self.add_btn = QPushButton(_t("transform.add"), self)
        self.edit_btn = QPushButton(_t("transform.edit"), self)
        self.duplicate_btn = QPushButton(_t("transform.duplicate"), self)
        self.remove_btn = QPushButton(_t("transform.remove"), self)
        self.customize_btn = QPushButton(latex_word("customize"), self)
        self.customize_btn.setToolTip(latex_word("customize.tip"))
        self.customize_btn.clicked.connect(self.customize_scenario)
        self.add_btn.clicked.connect(self.add_scenario)
        self.edit_btn.clicked.connect(self.edit_scenario)
        self.duplicate_btn.clicked.connect(self.duplicate_scenario)
        self.remove_btn.clicked.connect(self.remove_scenario)
        for button in (self.add_btn, self.edit_btn, self.duplicate_btn, self.remove_btn, self.customize_btn):
            row.addWidget(button)
        row.addStretch(1)
        self.open_stylesheet_btn = QPushButton(_t("transform.open_stylesheet"), self)
        self.open_stylesheet_btn.clicked.connect(self.open_stylesheet)
        row.addWidget(self.open_stylesheet_btn)
        self.tei_stylesheets_btn = QPushButton(_t("tei_stylesheets.menu"), self)
        self.tei_stylesheets_btn.clicked.connect(self.tei_stylesheets)
        row.addWidget(self.tei_stylesheets_btn)
        root.addLayout(row)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, parent=self)
        self.preview_btn = self.buttons.addButton(_t("transform.preview"), QDialogButtonBox.ButtonRole.ActionRole)
        self.run_btn = self.buttons.addButton(_t("transform.run"), QDialogButtonBox.ButtonRole.AcceptRole)
        self.preview_btn.clicked.connect(lambda: self._choose(True))
        self.run_btn.clicked.connect(lambda: self._choose(False))
        self.buttons.rejected.connect(self.reject)
        root.addWidget(self.buttons)
        # Scénario à exécuter quand la liste se ferme : (scénario, aperçu) ;
        # ou scénario dont la feuille est à ouvrir.
        self.chosen = None
        self.open_requested = None
        self._open_after = False
        self._refresh()

    # --- Liste ------------------------------------------------------------------

    def _refresh(self, select=None):
        """Remplit les deux groupes, et le sous-groupe « TEI Stylesheets »
        des scénarios prédéfinis ; ``select`` : ``(groupe, rang)`` à
        choisir. Chaque ligne porte sa clé ``(groupe, rang)``."""
        sources = project_sources(self._project)
        if self.tei_group is not None:
            self._tei_expanded = self.tei_group.isExpanded()
        self.tei_group = None
        for name, group, scenarios in (("project", self.project_group, self._scenarios),
                                       ("predefined", self.predefined_group, self._predefined)):
            group.takeChildren()
            for rank, scenario in enumerate(scenarios):
                parent = group
                if name == "predefined" and is_tei_scenario(scenario):
                    parent = self._tei_group()
                problems = scenario_problems(scenario, self._project, self._current, sources)
                item = QTreeWidgetItem(parent, [scenario.name, source_label(scenario), engine_label(scenario.engine),
                                                problem_text(problems[0]) if problems else ""])
                item.setData(0, Qt.ItemDataRole.UserRole, (name, rank))
                if problems:
                    item.setToolTip(3, "\n".join(problem_text(problem) for problem in problems))
                    item.setForeground(3, Qt.GlobalColor.darkRed)
            group.setExpanded(True)
        if self.tei_group is not None:
            self.tei_group.setExpanded(self._tei_expanded)
        for column in range(4):
            self.tree.resizeColumnToContents(column)
        if select is not None:
            item = self.item_for(*select)
            if item is not None:
                if item.parent() is self.tei_group:
                    self.tei_group.setExpanded(True)
                self.tree.setCurrentItem(item)
        self._update_buttons()

    def _tei_group(self):
        """Le sous-groupe « TEI Stylesheets », créé au premier scénario TEI."""
        if self.tei_group is None:
            self.tei_group = QTreeWidgetItem(self.predefined_group, [_t("transform.group.tei")])
            self.tei_group.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.tei_group.setFirstColumnSpanned(True)
        return self.tei_group

    def item_for(self, group, rank):
        """La ligne du scénario ``(group, rang)``, ou None."""
        groups = [self.project_group if group == "project" else self.predefined_group]
        while groups:
            parent = groups.pop()
            for index in range(parent.childCount()):
                child = parent.child(index)
                if child.data(0, Qt.ItemDataRole.UserRole) == (group, rank):
                    return child
                groups.append(child)
        return None

    def selected(self):
        """``(groupe, rang, scénario)`` choisi, ou None."""
        item = self.tree.currentItem()
        key = item.data(0, Qt.ItemDataRole.UserRole) if item is not None else None
        if not key:
            return None
        group, rank = key
        scenarios = self._scenarios if group == "project" else self._predefined
        return (group, rank, scenarios[rank]) if 0 <= rank < len(scenarios) else None

    def selected_scenario(self):
        """Scénario choisi dans la liste (du projet ou prédéfini), ou None."""
        chosen = self.selected()
        return chosen[2] if chosen is not None else None

    def _update_buttons(self, *_args):
        chosen = self.selected()
        own = chosen is not None and chosen[0] == "project"
        self.edit_btn.setEnabled(own)
        self.remove_btn.setEnabled(own)
        self.customize_btn.setEnabled(chosen is not None and uses_options(chosen[2].xslt))
        for button in (self.duplicate_btn, self.preview_btn, self.run_btn):
            button.setEnabled(chosen is not None)
        stylesheet = stylesheet_path(chosen[2], self._project) if own else None
        self.open_stylesheet_btn.setEnabled(stylesheet is not None and stylesheet.is_file())
        predefined_chosen = chosen is not None and chosen[0] == "predefined"
        self.open_stylesheet_btn.setToolTip(_t("transform.open_stylesheet.predefined" if predefined_chosen
                                               else "transform.open_stylesheet.tip"))

    def _choose(self, preview):
        """« Aperçu » ou « Exécuter » : la liste se ferme sur ce choix."""
        scenario = self.selected_scenario()
        if scenario is not None:
            self.chosen = (scenario, preview)
            self.accept()

    def tei_stylesheets(self):
        """« TEI Stylesheets… » : la fenêtre des TEI Stylesheets ; au retour,
        les problèmes des scénarios sont relevés de nouveau."""
        TeiStylesheetsDialog(self).exec()
        self._refresh()

    def open_stylesheet(self):
        """« Ouvrir la feuille » d'un scénario du projet : la liste se ferme."""
        chosen = self.selected()
        if chosen is None or chosen[0] != "project":
            return False
        self.open_requested = chosen[2]
        self.accept()
        return True

    def _then_open(self, scenario):
        """Après « Ouvrir la feuille » dans la boîte du scénario enregistré."""
        if self._open_after:
            self.open_requested = scenario
            self.accept()
        return True

    # --- Modifications ----------------------------------------------------------

    def _names(self, skip=None):
        return [scenario.name for scenario in self._scenarios if scenario is not skip]

    def _store(self, scenarios, current):
        if not self._save(scenarios):
            return False
        self._scenarios = list(scenarios)
        self._refresh(("project", current))
        return True

    def _ask(self, scenario, skip=None):
        dialog = ScenarioDialog(scenario, self._project, self._names(skip), self._current, self)
        self._open_after = False
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        self._open_after = dialog.open_after
        return dialog.scenario()

    def add_scenario(self):
        """« Ajouter… » : la feuille et la CSS de la Vue XSLT / CSS sont proposées."""
        css = scenario_path(self._project, self._project.css) if Path(self._project.css).is_file() else ""
        scenario = self._ask(TransformScenario("", scenario_path(self._project, self._project.xslt), "", css=css))
        if scenario is None:
            return False
        return self._store(self._scenarios + [scenario], len(self._scenarios)) and self._then_open(scenario)

    def edit_scenario(self):
        """« Modifier… » (ou double-clic) : la boîte du scénario du projet choisi,
        puis l'enregistrement ; « Ouvrir la feuille » dans la boîte ferme ensuite
        la liste. Un scénario prédéfini ne se modifie pas (il se duplique). False
        si rien n'est changé ou que l'enregistrement échoue."""
        chosen = self.selected()
        if chosen is None or chosen[0] != "project":
            return False
        _group, index, old = chosen
        scenario = self._ask(old, skip=old)
        if scenario is None:
            return False
        scenarios = list(self._scenarios)
        scenarios[index] = scenario
        return self._store(scenarios, index) and self._then_open(scenario)

    def customize_scenario(self):
        """« Personnaliser… » : le formulaire de l'édition imprimée, directement.
        Un scénario prédéfini réglé ainsi devient un scénario du projet. False
        si rien n'est changé ou que l'enregistrement échoue."""
        chosen = self.selected()
        if chosen is None or not uses_options(chosen[2].xslt):
            return False
        group, index, old = chosen
        # La boîte du scénario, non montrée, fournit les menus du projet et les paramètres.
        form = ScenarioDialog(old, self._project, parent=self)
        accepted = form.customize(self._scenarios)
        form.deleteLater()
        if not accepted:
            return False
        if group == "project":
            scenarios = list(self._scenarios)
            scenarios[index] = replace(old, params=form.params())
            return self._store(scenarios, index)
        scenario = replace(old, name=self._free_name(old.name), params=form.params())
        return self._store(self._scenarios + [scenario], len(self._scenarios))

    def _free_name(self, original):
        names, name, rank = set(self._names()), original, 1
        while name in names:
            name = _t("transform.copy_name", name=original) + (f" {rank}" if rank > 1 else "")
            rank += 1
        return name

    def duplicate_scenario(self):
        """« Dupliquer… » : copie dans le projet, sous un nom libre."""
        chosen = self.selected()
        if chosen is None:
            return False
        original = chosen[2]
        scenario = self._ask(replace(original, name=self._free_name(original.name)))
        if scenario is None:
            return False
        return self._store(self._scenarios + [scenario], len(self._scenarios)) and self._then_open(scenario)

    def remove_scenario(self):
        """« Supprimer » : retire du projet le scénario choisi, après confirmation,
        et enregistre ; un scénario prédéfini ne se supprime pas. False si rien
        n'est retiré."""
        chosen = self.selected()
        if chosen is None or chosen[0] != "project":
            return False
        _group, index, scenario = chosen
        answer = QMessageBox.question(
            self, self.windowTitle(), _t("transform.remove.question", name=scenario.name),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return False
        return self._store(self._scenarios[:index] + self._scenarios[index + 1:], -1)


def _worker_command():
    """Commande du processus de transformation (None : Varians relancé)."""
    return None


class TransformScenariosMixin(LatexWindowsMixin):
    """Méthodes de MainWindow : voir la docstring du module.

    Une exécution (``run_transform_scenario``) : vérifier le scénario,
    enregistrer ce qu'il lit, lancer son processus (``TransformRunner``),
    montrer « Transformation en cours… » au-delà d'une demi-seconde, puis le
    compte rendu (« Ouvrir », journal en détail) ou l'erreur. L'aperçu écrit
    dans un dossier temporaire de la session et s'ouvre aussitôt."""

    transform_progress = None
    _transform_runner = None
    _transform_running = None
    _transform_preview_folder = None
    _LAST_SCENARIO_SETTING = "transformLastScenario"

    # --- Liste, bouton et menu ----------------------------------------------------

    def tei_stylesheets_dialog(self):
        """Fichier ▸ « TEI Stylesheets… » (V0.9.2.2)."""
        dialog = TeiStylesheetsDialog(self)
        dialog.exec()
        return dialog

    def transform_scenarios_dialog(self):
        """Fichier ▸ « Scénarios de transformation… »."""
        dialog = ScenarioListDialog(self.project, self.project.transformations, self._save_transformations,
                                    self._transform_current_path(), self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            if dialog.open_requested is not None:
                self.open_scenario_stylesheet(dialog.open_requested)
            elif dialog.chosen is not None:
                scenario, preview = dialog.chosen
                self.run_transform_scenario(scenario, preview=preview)
        return dialog

    def open_scenario_stylesheet(self, scenario):
        """« Ouvrir la feuille » : affiche la feuille du scénario comme un
        document du projet (inscrit au besoin). Une feuille de Varians est
        d'abord copiée dans ``xslt/``, avec les feuilles qu'elle inclut ; une
        feuille hors du projet peut l'être,
        ou s'ouvrir sur place. Après une copie, le scénario emploie la copie.
        Une feuille des TEI Stylesheets n'est pas copiée : une feuille de
        personnalisation qui l'importe est créée (``_customize``)."""
        title = _t("transform.open_stylesheet")
        path = stylesheet_path(scenario, self.project)
        if path is None or not path.is_file():
            QMessageBox.warning(self, title, _t("transform.problem.xslt_missing", detail=scenario.xslt))
            return False
        if scenario.xslt.strip().startswith(TEI_PREFIX):
            return self._customize(scenario)
        root = self.project.root_dir.resolve()
        varians = scenario.xslt.strip().startswith(VARIANS_PREFIX)
        if varians or not path.is_relative_to(root):
            target = free_path(root / "xslt", path.name)
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Question)
            box.setWindowTitle(title)
            if varians:
                box.setText(_t("transform.open_stylesheet.varians", name=path.name, path=target,
                               scenario=scenario.name))
            else:
                box.setText(_t("transform.open_stylesheet.outside", scenario=scenario.name, path=path,
                               target=target))
            copy_btn = box.addButton(_t("transform.open_stylesheet.copy"), QMessageBox.ButtonRole.AcceptRole)
            in_place_btn = None if varians else box.addButton(_t("transform.open_stylesheet.in_place"),
                                                              QMessageBox.ButtonRole.ActionRole)
            cancel_btn = box.addButton(_t("common.cancel"), QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(copy_btn)
            box.setEscapeButton(cancel_btn)
            box.exec()
            clicked = box.clickedButton()
            if clicked is copy_btn:
                try:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, target)
                    # Les feuilles qu'elle inclut, si elles n'y sont pas déjà
                    # (apparat-commun.xsl pour edition-critique.xsl).
                    for relative in included_stylesheets(path):
                        included = target.parent / relative
                        if not included.exists():
                            included.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(path.parent / relative, included)
                except OSError as exc:
                    QMessageBox.critical(self, title, str(exc))
                    return False
                if not self._use_stylesheet(scenario, target):
                    return False
                self.statusBar().showMessage(_t("documents.add.copied", path=target), 6000)
                path = target
            elif in_place_btn is None or clicked is not in_place_btn:
                return False
        return self._show_stylesheet(path)

    def _customize(self, scenario):
        """Crée dans ``xslt/`` la feuille de personnalisation de la feuille des
        TEI Stylesheets du scénario (après accord), que le scénario emploie
        ensuite, et l'affiche. Les TEI Stylesheets ne sont pas modifiées."""
        title = _t("transform.open_stylesheet")
        raw = scenario.xslt.strip()
        name = raw[len(TEI_PREFIX):]
        target = free_path(self.project.root_dir.resolve() / "xslt", customization_name(raw))
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(title)
        box.setText(_t("transform.open_stylesheet.tei", name=name, path=target, scenario=scenario.name))
        create_btn = box.addButton(_t("transform.open_stylesheet.create"), QMessageBox.ButtonRole.AcceptRole)
        cancel_btn = box.addButton(_t("common.cancel"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(create_btn)
        box.setEscapeButton(cancel_btn)
        box.exec()
        if box.clickedButton() is not create_btn:
            return False
        text = customization_text(raw, _t("transform.customization.comment", name=name),
                                  _t("transform.customization.examples"))
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(text)
        except OSError as exc:
            QMessageBox.critical(self, title, str(exc))
            return False
        if not self._use_stylesheet(scenario, target):
            return False
        self.statusBar().showMessage(_t("transform.customization.created", path=target), 6000)
        return self._show_stylesheet(target)

    def _use_stylesheet(self, scenario, path):
        """Le scénario du projet emploie désormais la feuille ``path``."""
        changed = replace(scenario, xslt=scenario_path(self.project, path))
        return self._save_transformations([changed if s.name == scenario.name else s
                                           for s in self.project.transformations])

    def _show_stylesheet(self, path):
        """Affiche le document du projet ``path`` ; l'y inscrit d'abord s'il
        n'en est pas un."""
        for session in self.documents:
            if session.path and path_key(session.path) == path_key(path):
                if not self.show_document(session):
                    return False
                self.show_document_tab(session)
                return True
        return self._register_document(DocumentConfig(path))

    def _build_transform_button(self):
        """Bouton « Transformer ▾ » de la barre d'outils : un clic relance le
        dernier scénario (Ctrl+Shift+T), la flèche donne la liste."""
        self.transform_menu = QMenu(self)
        self.transform_menu.aboutToShow.connect(self._fill_transform_menu)
        self.action_transform = self._make_action(_t("toolbar.transform"), "Ctrl+Shift+T",
                                                  self.run_last_transform_scenario, _t("toolbar.transform.tip"))
        self.addAction(self.action_transform)
        self.transform_button = QToolButton(self)
        self.transform_button.setDefaultAction(self.action_transform)
        self.transform_button.setMenu(self.transform_menu)
        self.transform_button.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        return self.transform_button

    def _fill_transform_menu(self):
        """Scénarios du projet, prédéfinis, et ceux des TEI Stylesheets dans un
        sous-menu (V0.9.2.7) ; puis la liste des scénarios."""
        menu = self.transform_menu
        menu.clear()

        def add(target, scenario):
            action = target.addAction(scenario.name)
            action.triggered.connect(lambda _checked=False, s=scenario: self.run_transform_scenario(s))

        for scenario in self.project.transformations:
            add(menu, scenario)
        if self.project.transformations:
            menu.addSeparator()
        scenarios = predefined()
        for scenario in scenarios:
            if not is_tei_scenario(scenario):
                add(menu, scenario)
        tei = [scenario for scenario in scenarios if is_tei_scenario(scenario)]
        if tei:
            submenu = menu.addMenu(_t("transform.group.tei"))
            for scenario in tei:
                add(submenu, scenario)
        menu.addSeparator()
        self.fill_latex_menu(menu, [*self.project.transformations, *scenarios])
        menu.addAction(self.action_transform_scenarios)

    def _transform_current_path(self):
        """Fichier du document affiché, ou None."""
        document = getattr(self, "document", None)
        return Path(document.path) if document is not None and document.path else None

    def _save_transformations(self, scenarios):
        """Enregistre les scénarios du projet dans project.xml."""
        try:
            update_project_transformations(self.project.path, scenarios)
        except Exception as exc:
            QMessageBox.critical(self, _t("transform.title"), str(exc))
            return False
        self.project = replace(self.project, transformations=tuple(scenarios))
        return True

    # --- Dernier scénario ------------------------------------------------------------

    def _last_scenarios(self):
        try:
            value = json.loads(str(_settings().value(self._LAST_SCENARIO_SETTING, "{}") or "{}"))
        except ValueError:
            value = {}
        return value if isinstance(value, dict) else {}

    def _remember_transform_scenario(self, scenario):
        group = "predefined" if scenario in predefined() else "project"
        last = self._last_scenarios()
        last[path_key(self.project.path)] = [group, scenario.name]
        _settings().setValue(self._LAST_SCENARIO_SETTING, json.dumps(last, ensure_ascii=False))

    def last_transform_scenario(self):
        """Dernier scénario lancé dans ce projet, s'il existe encore."""
        entry = self._last_scenarios().get(path_key(self.project.path))
        if not isinstance(entry, list) or len(entry) != 2:
            return None
        group, name = entry
        scenarios = predefined() if group == "predefined" else self.project.transformations
        return next((scenario for scenario in scenarios if scenario.name == name), None)

    def run_last_transform_scenario(self):
        """Bouton « Transformer », Ctrl+Shift+T : sans dernier scénario, la liste."""
        scenario = self.last_transform_scenario()
        if scenario is None:
            self.transform_scenarios_dialog()
            return False
        return self.run_transform_scenario(scenario)

    # --- Exécution -------------------------------------------------------------------

    def transform_runner(self):
        """Le ``TransformRunner`` de la fenêtre, créé au premier appel et relié à
        ``_transform_finished`` ; il ne lance qu'une transformation à la fois."""
        if self._transform_runner is None:
            self._transform_runner = TransformRunner(_worker_command(), self)
            self._transform_runner.finished.connect(self._transform_finished)
        return self._transform_runner

    def run_transform_scenario(self, scenario, preview=False):
        """Lance ``scenario`` (``preview`` : dans un dossier temporaire, ouvert
        aussitôt). True si l'exécution a commencé ; le compte rendu vient
        quand le processus a fini."""
        runner = self.transform_runner()
        if runner.running():
            QMessageBox.information(self, _t("transform.title"), _t("transform.busy"))
            return False
        current = self._transform_current_path()
        problems = scenario_problems(scenario, self.project, current)
        if problems:
            QMessageBox.warning(self, _t("transform.title"), _t(
                "transform.cannot_run", name=scenario.name, problems="\n".join(problem_text(p) for p in problems)))
            return False
        latex = "generate" if preview else self.latex_choice(scenario)
        if latex is None:
            return False
        if latex == "generate" and not self._save_for_transform(scenario, current):
            return False
        output_dir = self._transform_preview_dir() if preview else None
        i18n = current_i18n()
        request = scenario_request(scenario, self.project, current, output_dir,
                                   language=i18n.language if i18n is not None else None)
        if latex == "compose":                       # le LaTeX modifié, sans repasser par l'édition
            request["op"] = "latex"
        if not preview:
            self._remember_transform_scenario(scenario)
        self._transform_running = (scenario, preview, request)
        runner.start(request)
        self._show_transform_progress(scenario)
        return True

    def _save_for_transform(self, scenario, current):
        """Enregistre ce que le scénario lit et qui est modifié : l'édition, ses
        parties et le fragment non appliqué (comme pour l'export web), le
        document ou le fichier source, la feuille et la CSS s'ils sont ouverts.
        False si l'un d'eux ne l'est pas."""
        source, assembled = scenario_source(scenario, self.project, current)
        if assembled and not self._save_edition_for_export():
            return False
        read = {path_key(path) for path in (source, stylesheet_path(scenario, self.project),
                                           resolve_path(self.project, scenario.css)) if path}
        for session in list(self.documents):
            if session.path is None or path_key(session.path) not in read:
                continue
            if session is self.document:
                if self._has_unsaved_work() and not self.save_contextual():
                    return False
            elif session.modified and not self._save_session(session):
                return False
        return True

    def _transform_preview_dir(self):
        """Dossier temporaire des aperçus, effacé à la fin de la session."""
        if self._transform_preview_folder is None:
            self._transform_preview_folder = tempfile.TemporaryDirectory(prefix="varians-apercu-")
        return Path(self._transform_preview_folder.name)

    def _show_transform_progress(self, scenario):
        progress = QProgressDialog(_t("transform.running", name=scenario.name), _t("transform.cancel"), 0, 0, self)
        progress.setWindowTitle(_t("transform.title"))
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(10 ** 8)         # montrée par la minuterie ci-dessous
        progress.setAutoClose(False)
        progress.setAutoReset(False)
        progress.canceled.connect(self.transform_runner().cancel)
        self.transform_progress = progress

        def show():
            if self.transform_progress is progress:
                progress.show()

        QTimer.singleShot(500, show)

    def _transform_finished(self, result):
        progress, self.transform_progress = self.transform_progress, None
        if progress is not None:
            progress.canceled.disconnect()
            progress.close()
            progress.deleteLater()
        if self._transform_running is None:
            return
        scenario, preview, request = self._transform_running
        self._transform_running = None
        if result.error_code == "cancelled":
            self.statusBar().showMessage(_t("transform.cancelled", name=scenario.name), 8000)
            return
        journal = transform_journal(result, request)
        latex = None if preview else scenario_latex(scenario, self.project)
        if latex is not None:
            self.refresh_latex_windows()
            latex = latex if latex.is_file() else None
        if not result.ok:
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Warning)
            box.setWindowTitle(_t("transform.failed.title"))
            box.setText(_t("transform.failed.text", name=scenario.name,
                           error=_t(f"transform.error.{result.error_code}", detail=result.error)))
            box.setDetailedText(journal)
            install_btn = latex_btn = None
            if result.error_code == "latex_missing" and latex_install.archive():
                box.setInformativeText(_t("transform.tectonic.offer"))
                install_btn = box.addButton(_t("transform.tectonic.install"), QMessageBox.ButtonRole.AcceptRole)
            elif latex is not None and result.error_code in ("latex_failed", "latex_package"):
                latex_btn = box.addButton(latex_editor_word("open"), QMessageBox.ButtonRole.ActionRole)
            box.addButton(_t("common.close"), QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if install_btn is not None and box.clickedButton() is install_btn:   # puis le scénario reprend
                latex_install_ui.install(self, lambda: self.run_transform_scenario(scenario, preview))
            elif latex_btn is not None and box.clickedButton() is latex_btn:
                self.open_latex(latex)
            return
        output = result.outputs[0]
        if preview:
            QDesktopServices.openUrl(QUrl.fromLocalFile(output))
            return
        text = _t("transform.done.text", name=scenario.name, count=len(result.outputs),
                  seconds=f"{result.seconds:.2f}", output=output)
        refused = [detail for code, detail in result.journal if code == "write_refused"]
        if refused:
            text += _t("transform.done.refused", files="\n".join(refused))
        for code, detail in result.journal:                # un PDF à relire, un script à lancer
            if code in ("latex_kept", "latex_unstable", "glyph_missing", "font_missing", "indesign_script"):
                text += "\n\n" + _t(f"transform.journal.{code}", detail=detail)
        box = QMessageBox(self)
        box.setWindowTitle(_t("transform.done.title"))
        box.setText(text)
        box.setDetailedText(journal)
        open_btn = box.addButton(_t("common.open"), QMessageBox.ButtonRole.AcceptRole)
        folder_btn = box.addButton(_t("common.open_folder"), QMessageBox.ButtonRole.ActionRole)
        latex_btn = None
        if latex is not None:
            latex_btn = box.addButton(latex_editor_word("open"), QMessageBox.ButtonRole.ActionRole)
        box.addButton(_t("common.close"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is open_btn:
            QDesktopServices.openUrl(QUrl.fromLocalFile(output))
        elif box.clickedButton() is folder_btn:                 # le dossier du résultat
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(output).parent)))
        elif latex_btn is not None and box.clickedButton() is latex_btn:
            self.open_latex(latex)


def transform_journal(result, request):
    """Journal d'une exécution, ligne à ligne, dans la langue de l'interface."""
    engine = engine_label(result.engine) + (f" — {result.version}" if result.version else "")
    lines = [_t("transform.journal.engine", engine=engine, seconds=f"{result.seconds:.2f}")]
    params = request.get("params") or []
    if params:
        lines.append(_t("transform.journal.params", params=" ; ".join(f"{name} = {value}" for name, value in params)))
    for code, detail in result.journal:
        lines.append(_t(f"transform.journal.{code}", detail=detail) if code in JOURNAL_CODES else f"{code}: {detail}")
    return "\n".join(lines)
