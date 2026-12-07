# -*- coding: utf-8 -*-
"""
/***************************************************************************
                                   gison3dmap
                                 A QGIS plugin
 Client for gison3dmap to project gis data in a physical terrain model
                              -------------------
        begin                : 2026-12-07
        git sha              : $Format:%H$
        copyright            : (C) 2026 by Alexandre Neto (for CCC Geomática)
        email                : alex.f.neto@gmail.com
 ***************************************************************************/

/***************************************************************************
 *                                                                         *
 *   This program is free software; you can redistribute it and/or modify  *
 *   it under the terms of the GNU General Public License as published by  *
 *   the Free Software Foundation; either version 2 of the License, or     *
 *   (at your option) any later version.                                   *
 *                                                                         *
 ***************************************************************************/
"""
# Gerar ficheiros de comandos: one gison3dmap command file per map theme
import os

from qgis.core import (
    Qgis,
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingParameterBoolean,
    QgsProcessingParameterFolderDestination,
)
from qgis.PyQt.QtCore import QCoreApplication

from gison3dmap.tools.layersxml import theme_commands
from gison3dmap.tools.utils import write_lines
import gison3dmap.tools.config as config

cfg = config.shared


class GenerateCommands(QgsProcessingAlgorithm):
    OUTPUT = 'OUTPUT'
    CLEAR = 'CLEAR'
    DRAW = 'DRAW'

    def tr(self, string):
        return QCoreApplication.translate('GenerateCommands', string)

    def createInstance(self):
        return GenerateCommands()

    def name(self):
        return 'gerarficheiroscomandos'

    def displayName(self):
        return self.tr('Gerar ficheiros de comandos')

    def shortHelpString(self):
        return self.tr(
            'Cria um ficheiro de comandos gison3dmap (.txt) por cada tema de '
            'mapa do projecto, com os comandos das camadas visíveis no tema. '
            'Os nomes dos temas definem os nomes dos ficheiros; acentos e '
            'espaços são removidos.<br><br>'
            'Opcionalmente o ficheiro começa com CLEAR e termina com DRAW.'
        )

    def flags(self):
        # applies map themes to the project, so it must run in the main thread
        try:
            no_threading = Qgis.ProcessingAlgorithmFlag.NoThreading
        except AttributeError:
            no_threading = QgsProcessingAlgorithm.FlagNoThreading
        return super().flags() | no_threading

    def initAlgorithm(self, config=None):
        self.addParameter(
            QgsProcessingParameterBoolean(
                self.CLEAR,
                self.tr('Incluir comando CLEAR'),
                defaultValue=cfg.clear_before_draw_map,
            )
        )
        self.addParameter(
            QgsProcessingParameterBoolean(
                self.DRAW,
                self.tr('Incluir comando DRAW'),
                defaultValue=True,
            )
        )
        self.addParameter(
            QgsProcessingParameterFolderDestination(
                self.OUTPUT,
                self.tr('Pasta de Output'),
            )
        )

    def processAlgorithm(self, parameters, context, feedback):
        folder = self.parameterAsFileOutput(parameters, self.OUTPUT, context)
        clear = self.parameterAsBool(parameters, self.CLEAR, context)
        draw = self.parameterAsBool(parameters, self.DRAW, context)

        project = context.project()
        if not project.mapThemeCollection().mapThemes():
            raise QgsProcessingException(self.tr('O projecto não tem temas de mapa.'))

        os.makedirs(folder, exist_ok=True)
        for _theme, name, commands in theme_commands(project, feedback):
            lines = (['CLEAR'] if clear else []) + commands + (['DRAW'] if draw else [])
            write_lines(os.path.join(folder, name + '.txt'), lines)

        return {self.OUTPUT: folder}
