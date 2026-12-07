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
import os

from qgis.core import QgsProcessingProvider
from qgis.PyQt.QtGui import QIcon

from .create_presentation import CreatePresentation
from .generate_commands import GenerateCommands


class Provider(QgsProcessingProvider):
    """Processing provider with the gison3dmap tools"""

    def loadAlgorithms(self):
        self.addAlgorithm(CreatePresentation())
        self.addAlgorithm(GenerateCommands())
        # add additional algorithms here

    def id(self):
        return 'gison3dmap'

    def name(self):
        return self.tr('gison3dmap')

    def icon(self):
        plugin_dir = os.path.dirname(os.path.dirname(__file__))
        return QIcon(os.path.join(plugin_dir, 'icons', 'logo_gison3dmap.jpg'))
