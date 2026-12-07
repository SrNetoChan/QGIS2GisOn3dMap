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
# Criar Apresentação: a gison3dmap presentation folder from the map themes
import os
import re
import unicodedata

from qgis.core import (
    Qgis,
    QgsLayerTreeModel,
    QgsLayoutExporter,
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingParameterBoolean,
    QgsProcessingParameterDefinition,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterLayout,
    QgsProcessingParameterString,
)
from qgis.PyQt.QtCore import QCoreApplication

from gison3dmap.tools import utils
from gison3dmap.tools.layersxml import layers_commands
import gison3dmap.tools.config as config

cfg = config.shared


def file_name(theme):
    """Theme name usable as file name and TITLE.

    No accents, no spaces and no characters Windows forbids in file names.
    """
    name = unicodedata.normalize('NFKD', theme)
    name = name.encode('ascii', 'ignore').decode('ascii')
    name = re.sub(r'\s+', '_', name.strip())
    return re.sub(r'[<>:"/\\|?*]', '', name)


def write_lines(path, lines):
    # same as the files the server and Android client read: ANSI, Windows line ends
    with open(
        path, 'w', encoding='cp1252', errors='replace', newline='\r\n'
    ) as f:
        f.write('\n'.join(lines) + '\n')


def existing_title(ini_path):
    """TITLE of an existing map .ini, so titles edited by the user are kept."""
    if not os.path.exists(ini_path):
        return None
    with open(ini_path, encoding='cp1252', errors='replace') as f:
        for line in f:
            if line.startswith('TITLE='):
                return line.rstrip('\r\n')[len('TITLE='):]
    return None


def yn(value):
    return 'Y' if value else 'N'


class CreatePresentation(QgsProcessingAlgorithm):
    OUTPUT = 'OUTPUT'
    TITLE = 'TITLE'
    SHOW_MM_FILES = 'SHOW_MM_FILES'
    LAYOUT = 'LAYOUT'
    CREATE_MAP_IMAGES = 'CREATE_MAP_IMAGES'
    CLEAR_BEFORE_DRAW = 'CLEAR_BEFORE_DRAW'
    RECREATE_ALL = 'RECREATE_ALL'

    def tr(self, string):
        return QCoreApplication.translate('CreatePresentation', string)

    def createInstance(self):
        return CreatePresentation()

    def name(self):
        return 'criarapresentacao'

    def displayName(self):
        return self.tr('Criar Apresentação')

    def shortHelpString(self):
        return self.tr(
            'Cria uma apresentação gison3dmap a partir dos temas de mapa do '
            'projecto: um mapa por tema. Os nomes dos temas definem os nomes '
            'dos ficheiros e a ordem (ex.: 01-Enquadramento); acentos e espaços '
            'são removidos.<br><br>'
            'Na pasta raiz são criados dir.ini, um .ini por mapa e as pastas '
            '_cmds, _cmds_map, _cmds_display, _displays e _mm_images. Os TITLE '
            'alterados nos .ini e as imagens existentes em _mm_images são '
            'mantidos ao recriar a apresentação.<br><br>'
            'Com "Ligação com ficheiros multimédia", cada tema é aplicado e o '
            'layout escolhido é exportado para _mm_images.<br><br>'
            'Em Parâmetros avançados, "Recriar tudo" substitui também os TITLE '
            'editados e as imagens existentes, e remove os ficheiros (.ini, '
            '_cmds, _cmds_map, _mm_images) de temas que já não existem no '
            'projecto.'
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
            QgsProcessingParameterFolderDestination(
                self.OUTPUT,
                self.tr('Pasta raiz da apresentação'),
            )
        )
        self.addParameter(
            QgsProcessingParameterString(
                self.TITLE,
                self.tr('Nome da apresentação'),
                optional=True,
            )
        )
        self.addParameter(
            QgsProcessingParameterBoolean(
                self.SHOW_MM_FILES,
                self.tr('Ligação com ficheiros multimédia'),
                defaultValue=True,
            )
        )
        self.addParameter(
            QgsProcessingParameterLayout(
                self.LAYOUT,
                self.tr('Layout para as imagens multimédia'),
                optional=True,
            )
        )
        self.addParameter(
            QgsProcessingParameterBoolean(
                self.CREATE_MAP_IMAGES,
                self.tr('Gerar imagens dos mapas (PUT)'),
                defaultValue=False,
            )
        )
        self.addParameter(
            QgsProcessingParameterBoolean(
                self.CLEAR_BEFORE_DRAW,
                self.tr('Executar CLEAR antes de DRAW'),
                defaultValue=cfg.clear_before_draw_map,
            )
        )

        recreate = QgsProcessingParameterBoolean(
            self.RECREATE_ALL,
            self.tr('Recriar tudo (substitui TITLE editados e imagens, '
                    'remove mapas de temas que já não existem)'),
            defaultValue=False,
        )
        try:
            advanced = Qgis.ProcessingParameterFlag.Advanced
        except AttributeError:
            advanced = QgsProcessingParameterDefinition.FlagAdvanced
        recreate.setFlags(recreate.flags() | advanced)
        self.addParameter(recreate)

    def remove_leftovers(self, root, names, feedback):
        """Delete map files of themes no longer in the project.

        Only the file types this tool writes are touched.
        """
        keep = {'dir'} | names
        targets = (
            ('', '.ini'),
            ('_cmds', '.txt'),
            ('_cmds_map', '.txt'),
            ('_mm_images', '.png'),
        )
        for folder, ext in targets:
            path = os.path.join(root, folder)
            for f in os.listdir(path):
                stem, f_ext = os.path.splitext(f)
                f_path = os.path.join(path, f)
                if f_ext.lower() == ext and stem not in keep and os.path.isfile(f_path):
                    os.remove(f_path)
                    feedback.pushInfo(self.tr('Removido: ') + os.path.join(folder, f))

    def processAlgorithm(self, parameters, context, feedback):
        root = self.parameterAsFileOutput(parameters, self.OUTPUT, context)
        title = self.parameterAsString(parameters, self.TITLE, context)
        show_mm = self.parameterAsBool(parameters, self.SHOW_MM_FILES, context)
        layout = self.parameterAsLayout(parameters, self.LAYOUT, context)
        create_images = self.parameterAsBool(
            parameters, self.CREATE_MAP_IMAGES, context
        )
        clear = self.parameterAsBool(parameters, self.CLEAR_BEFORE_DRAW, context)
        recreate = self.parameterAsBool(parameters, self.RECREATE_ALL, context)

        if not title:
            title = os.path.basename(root)

        if create_images:
            feedback.pushWarning(
                self.tr('Gerar imagens dos mapas (PUT) ainda não está implementado; '
                        'opção ignorada.')
            )
        if show_mm and layout is None:
            feedback.reportError(
                self.tr('Ligação com ficheiros multimédia sem layout escolhido: '
                        'as imagens em _mm_images não serão geradas.')
            )

        project = context.project()
        themes = project.mapThemeCollection()
        theme_names = themes.mapThemes()
        if not theme_names:
            raise QgsProcessingException(self.tr('O projecto não tem temas de mapa.'))

        folders = ('_cmds', '_cmds_map', '_cmds_display', '_displays', '_mm_images')
        for folder in folders:
            os.makedirs(os.path.join(root, folder), exist_ok=True)

        write_lines(
            os.path.join(root, 'dir.ini'),
            [
                'TITLE=' + title,
                'SHOW_MM_FILES=' + yn(show_mm),
                'CREATE_MAP_IMAGES=N',
                'CLEAR_BEFORE_DRAW=' + yn(clear),
            ],
        )

        model = QgsLayerTreeModel(project.layerTreeRoot())
        for i, theme in enumerate(theme_names):
            if feedback.isCanceled():
                break

            name = file_name(theme)
            feedback.pushInfo(theme)
            cmds_map_path = os.path.join(root, '_cmds_map', name + '.txt')
            image_path = os.path.join(root, '_mm_images', name + '.png')
            ini_path = os.path.join(root, name + '.ini')

            with utils.theme_applied(project, theme, model):
                layers = themes.mapThemeVisibleLayers(theme)
                commands, skipped = layers_commands(layers)
                for layer_name in skipped:
                    feedback.pushWarning(
                        self.tr('Camada não compatível com gison3dmap: ') + layer_name
                    )
                write_lines(cmds_map_path, commands)

                export_image = recreate or not os.path.exists(image_path)
                if show_mm and layout is not None and export_image:
                    result = QgsLayoutExporter(layout).exportToImage(
                        image_path, QgsLayoutExporter.ImageExportSettings()
                    )
                    if result != QgsLayoutExporter.ExportResult.Success:
                        feedback.reportError(
                            self.tr('Erro ao exportar a imagem ') + image_path
                        )

            map_commands = ['CLEAR'] if clear else []
            map_commands.append('EXECUTE ' + cfg.do_file_mapping(cmds_map_path))
            if show_mm:
                image_remote = cfg.do_file_mapping(image_path)
                map_commands.append('IMAGE , 0, OPEN, ' + image_remote)
            map_commands.append('DRAW')

            ini_title = None if recreate else existing_title(ini_path)
            ini_lines = ['TITLE=' + (ini_title or name)]
            ini_lines += ['MAP=' + c for c in map_commands]
            write_lines(ini_path, ini_lines)
            write_lines(os.path.join(root, '_cmds', name + '.txt'), map_commands)

            feedback.setProgress(100 * (i + 1) / len(theme_names))

        if recreate and not feedback.isCanceled():
            names = {file_name(t) for t in theme_names}
            self.remove_leftovers(root, names, feedback)

        return {self.OUTPUT: root}
