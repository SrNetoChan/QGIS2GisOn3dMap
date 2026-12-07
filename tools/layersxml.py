# -*- coding: utf-8 -*-
"""
/***************************************************************************
                                   gison3dmap
                                 A QGIS plugin
 Client for gison3dmap to project gis data in a physical terrain model
                              -------------------
        begin                : 2015-07-24
        git sha              : $Format:%H$
        copyright            : (C) 2015-2026 by Alexandre Neto (for CCC Geomática)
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
import xml.etree.ElementTree as ET
import re

from qgis.core import (
    QgsLayerTreeModel,
    QgsRasterLayer,
    QgsTextBackgroundSettings,
    QgsVectorLayer,
)
from qgis.PyQt.QtCore import QCoreApplication

import gison3dmap.tools.utils as utils
import gison3dmap.tools.config as config

# Get current settings from the config module
cfg = config.shared


def get_layer_legend(layer):
    """
    Converts Layer's Symbols and Labels properties to gison3dmap XML

    :param layer: A non plugin map Layer
    :type layer: QgsMapLayer

    :returns: XML with all needed information about the layer
    :rtype: String
    """
    if isinstance(layer, QgsVectorLayer):

        renderer = layer.renderer()

        # Check if render is supported by gison3dmap
        if renderer.type() not in ('singleSymbol', 'categorizedSymbol', 'graduatedSymbol', 'RuleRenderer'):
            # If renderer is not supported
            return None
        else:
            # Creates basic XML structure
            layer_legend = ET.Element('LayerLegend')
            vector_layer_legend = ET.SubElement(layer_legend, 'VectorLayerLegend')
            legend = ET.SubElement(vector_layer_legend, 'Legend')

            # Getting layer's transparency to further use in feature's colors
            layer_alpha = layer.opacity()

            if renderer.type() == 'singleSymbol':
                symbol = renderer.symbol()
                alpha_factor = symbol.opacity() * layer_alpha
                symbol_layer = symbol.symbolLayers()[0]  # only considers first layer of symbol
                set_vector_legend(legend, alpha_factor, symbol_layer)

            elif renderer.type() in ('graduatedSymbol', 'categorizedSymbol' ):
                set_vector_legend(legend, layer_alpha)
                legend.set('FieldName', renderer.classAttribute())

                if renderer.type() == 'categorizedSymbol':
                    value_breaks = renderer.categories()
                else:
                    value_breaks = renderer.ranges()

                for value_break in value_breaks:
                    set_break(legend, value_break, layer_alpha)

            # TODO: Add support to RuleRenderer
            # elif renderer.type() == 'RuleRenderer':
            #     rule_list = []
            #     for children in renderer.rootRule().children():
            #         getRules(rule_list, children)
            #     rules = rule_list
            else:
                print('This renderer is not supported by gison3dmap')

            # only simple labeling is supported (rule-based has no single settings object)
            if layer.labelsEnabled() and layer.labeling() and layer.labeling().type() == 'simple':
                label_layer = ET.SubElement(layer_legend, 'LabelLayer')
                set_label(label_layer, layer.name(), layer.labeling().settings())

    elif isinstance(layer, QgsRasterLayer):
        renderer = layer.renderer()

        # Create XML with Basic elements of a raster layer
        layer_legend = ET.Element('RasterVSLayer')
        layer_legend.set('Nome', layer.name())

        # Getting Layer Filename
        provider = layer.dataProvider()
        source = re.sub(r'(.*)\|layerid=\d+', r'\1', provider.dataSourceUri())
        source = cfg.do_file_mapping(source)
        layer_legend.set('Filename', source)

        # Setting default values
        layer_legend.set('Enabled', 'True') # FIXME:: Don't know what this is...
        layer_legend.set('MinVisible', '0') # FIXME:: Not sure what this is...
        layer_legend.set('MaxVisible', '1.79769313486232E+308') # FIXME:: Not sure what this is...

        if renderer.type() in ('singlebandpseudocolor', 'singlebandgray'):

            color_blend = ET.SubElement(layer_legend, 'ColorBlend')
            colors = ET.SubElement(color_blend, 'Colors')
            positions = ET.SubElement(color_blend, 'Positions')

            if renderer.type() == 'singlebandpseudocolor':
                color_ramp = renderer.shader().rasterShaderFunction().colorRampItemList()
                for item in color_ramp:
                    color = ET.SubElement(colors,'color')
                    argb = [item.color.alpha(), item.color.red(), item.color.blue(), item.color.green()]
                    argb = [str(x) for x in argb]

                    color.set('cor', ','.join(argb))
                    position = ET.SubElement(positions,'position')
                    position.set('value', str(item.value))

            if renderer.type() == 'singlebandgray':
                if renderer.gradient() == 0: # Gradient Black to White
                    color_0 = '255,0,0,0'
                    color_1 = '255,255,255,255'
                else: # Gradient Black to White
                    color_1 = '255,0,0,0'
                    color_0 = '255,255,255,255'

                ET.SubElement(colors, 'color', {'cor':color_0})
                ET.SubElement(colors, 'color', {'cor':color_1})

                minValue = renderer.contrastEnhancement().minimumValue()
                maxValue = renderer.contrastEnhancement().maximumValue()

                ET.SubElement(positions, 'position', {'value':str(minValue)})
                ET.SubElement(positions, 'position', {'value':str(maxValue)})

    else: # Plugin Layer
        return None

    # create xml string from etree element and decode it to unicode for further processing
    xml_string = ET.tostring(layer_legend, encoding='UTF-8')
    xml_string = xml_string.decode('UTF-8')
    # all elements must be represented in on single line, so remove inconvenient end of line characters
    xml_string = xml_string.replace('\n', '')
    return xml_string


def set_vector_legend(legend, alpha_factor, symbol_layer=None):
    """
    Function to fill legend attributes with values from the symbolLayer
    """
    # Set default values for the case that layer_symbol arguments is not declared
    legend.set('BackColor', '')
    legend.set('LineColor', '')
    legend.set('Width', '2')
    legend.set('ImagePath', '')
    legend.set('ImageScale', '1')
    legend.set('EnableHatch', 'False')
    legend.set('Hatch', '0')
    legend.set('FieldName', '')
    legend.set('DashPattern', '')  # FIXME Need to understand how dash Pattern is read in gison3dmap
    legend.set('CampoRotacao', '')
    legend.set('CorSel', '255,255,255,0')

    # Check the type of symbolLayer and fill the legend attributes according
    if symbol_layer:
        layer_type = symbol_layer.layerType()
        properties = symbol_layer.properties()

        if layer_type == 'SimpleFill':
            if properties['style'] != 'no':
                legend.set('BackColor', utils.rgba2argb(properties['color'], alpha_factor))

            if properties['style'] not in ('solid','no'):
                legend.set('EnableHatch', 'True')
                legend.set('Hatch', '0') # FIXME:: Hatchs in QGIS are different from gison3dmap

            if properties['outline_style'] != 'no':
                legend.set('LineColor', utils.rgba2argb(properties['outline_color'], alpha_factor))

            legend.set('Width', utils.mm2px(properties['outline_width']))
            legend.set('DashPattern', '')  # ??

        elif layer_type == 'SimpleMarker':
            print(properties)
            legend.set('BackColor', utils.rgba2argb(properties['color'], alpha_factor))

            if properties['outline_style'] != 'no':
                legend.set('LineColor', utils.rgba2argb(properties['outline_color'], alpha_factor))

            legend.set('Width', utils.mm2px(properties['size']))
            legend.set('DashPattern', '')  # ??

        elif layer_type == 'SimpleLine':
            if properties['line_style'] != 'no':
                legend.set('LineColor', utils.rgba2argb(properties['line_color'], alpha_factor))
            legend.set('Width', utils.mm2px(properties['line_width']))
            legend.set('DashPattern', '')  # ??

        elif layer_type == 'ImageFill':
            legend.set('ImagePath', properties['imageFile'])
            legend.set('ImageScale', '1')
        else:
            legend.set('BackColor', utils.random_color())
            legend.set('LineColor', utils.random_color())


def set_break(legend, value_break, layer_alpha):
    """
    Create legend's breaks to represent categories or ranges

    :param value_break: range or category object
    """
    symbol = value_break.symbol()
    alpha_factor = symbol.opacity() * layer_alpha

    symbol_layer = symbol.symbolLayers()[0]
    layer_type = symbol_layer.layerType()
    properties = symbol_layer.properties()

    # Create a new break sub-element in legend
    legend_break = ET.SubElement(legend, 'Break')

    # setting default values
    color = ''
    line_color = ''
    if layer_type == 'SimpleMarker' or layer_type == 'SimpleFill':
        if properties['style'] != 'no':
            color = utils.rgba2argb(properties['color'], alpha_factor)
        if properties['outline_style'] != 'no':
            line_color = utils.rgba2argb(properties['outline_color'], alpha_factor)
        line_width = properties['outline_width']

    elif layer_type == 'SimpleLine':
        if properties['line_style'] != 'no':
            line_color = utils.rgba2argb(properties['line_color'], alpha_factor)
        line_width = properties['line_width']
    else:
        color = utils.random_color()
        line_color = '255,0,0,0'
        line_width = '1'
        print('Not possible to render the symbol properly a default was used instead')

    legend_break.set('EndColor', color)
    legend_break.set('StartColor', color)
    legend_break.set('OutlineEndColor', line_color)
    legend_break.set('OutlineStartColor', line_color)

    # Check if value_break has a single value or a lower and upper value
    # This is the only difference between graduated ranges and categorized categories
    try:
        # This will run for graduated layers
        legend_break.set('StartText', '{:.9f}'.format(value_break.lowerValue()))
        legend_break.set('EndText', '{:.9f}'.format(value_break.upperValue()))
    except AttributeError:
        # This will run for categorized layers
        value = value_break.value()
        # Convert to string in case of non string values
        if not isinstance(value, str):
            value = str(value)
        legend_break.set('StartText', value) # FIXME::Must check if values are always strings
        legend_break.set('EndText', value)

    legend_break.set('Rotulo', value_break.label())
    legend_break.set('Imagem', '')
    legend_break.set('Width', str(utils.mm2px(line_width)))


def set_label(label_layer, layer_name, lab_set):
    """
    Fills label attributes with values from the layers label object
    :param lab_set: Layer Label settings
    :type lab_set: QgsPalLayerSettings
    """
    label_layer.set('Nome', layer_name)
    # See if label is built by a single field or expression
    if lab_set.isExpression:
        field_name = ''
        is_exp_enable = 'True'
        expression = lab_set.getLabelExpression().dump() #FIXME:: Need to check Expressions syntax
    else:
        field_name = lab_set.fieldName
        is_exp_enable = 'False'
        expression = ''

    label_layer.set('ColunaTexto', field_name)
    label_layer.set('ExpressaoRotulo', expression)
    label_layer.set('ColunaRotacao', '')
    label_layer.set('Prioridade', str(10 * lab_set.priority))
    label_layer.set('CollisionDetection', 'True')
    # label_layer.set('Cor', lab_set.textColor)
    label_layer.set('Cor', '-16777216') # FIXME:: não tenho a certeza de qual a nomenclatura destas cores
    label_layer.set('Activo', 'True')
    label_layer.set('ExpressaoActiva', is_exp_enable)
    if lab_set.scaleVisibility:
        # QGIS 3+: minimumScale is the most zoomed-out denominator (largest number)
        min_scale = str(lab_set.maximumScale)
        max_scale = str(lab_set.minimumScale)
    else:
        min_scale = '0'
        max_scale = '1.79769313486232E+308'

    label_layer.set('MaxRotuloVisible', max_scale)
    label_layer.set('MinRotuloVisible', min_scale)
    label_layer.set('CollisionBufferW', '0')
    label_layer.set('CollisionBufferH', '0')

    text_format = lab_set.format()
    cor_fundo = ET.SubElement(label_layer, 'CorFundo')

    # Check if Background option is On
    if text_format.background().enabled():
        # Currently gison3dmap only supports Rectangular Shape
        if text_format.background().type() == QgsTextBackgroundSettings.ShapeType.ShapeRectangle:
            #qglab_set.shapeFillColor # FIXME:: Need to convert to this kind of colors
            cor_fundo.set('Cor', '16777215') #hardcoded as White
        else:
            print('The label background type is not supported. Choose Rectangular instead.')

    if text_format.buffer().enabled():
        halo = ET.SubElement(label_layer, 'halo')
        #halo.set('HaloCor', str(lab_set.bufferColor)) FIXME:: Need to convert color to
        halo.set('HaloCor', "16777215") # hardcoded as white
        halo.set('HaloTamanho', utils.mm2px(text_format.buffer().size()))

    offset = ET.SubElement(label_layer, 'Offset')
    # This assumes that we are using mm.
    offset.set('OffsetX', utils.mm2px(lab_set.xOffset))
    offset.set('OffsetY', utils.mm2px(lab_set.yOffset))

    fonte = ET.SubElement(label_layer, 'Fonte')
    font = text_format.font()
    fonte.set('Tamanho', '{:.1f}'.format(text_format.size()))
    fonte.set('Nome', font.family())
    fonte.set('StrikeOut', str(font.strikeOut()))
    fonte.set('Underline', str(font.underline()))
    fonte.set('Bold', str(font.bold()))
    fonte.set('Italic', str(font.italic()))


def define_layer(layer):
    layer_name = layer.name()
    provider = layer.dataProvider()
    source = re.sub(r'(.*)\|layerid=\d+', r'\1', provider.dataSourceUri())
    # case there is a subset definition remove it
    source = re.sub(r'(.*)\|subset.*', r'\1', source)

    # Call function to do file mapping between local source and remote source
    source = cfg.do_file_mapping(source)

    # If layer is vectorlayer get storage type
    if isinstance(layer, QgsVectorLayer):
        # provider_type = provider.storageType() #FIXME:: Make it work for other providers
        provider_type = 'SHP' # Hardcoded for shapefile only
        result = layer_name + ',' + provider_type + ',' + source
    else:
        result = layer_name + ',' + source

    return result


def get_layer_filter(layer):
    subset_string = layer.dataProvider().subsetString()
    if len(subset_string) == 0:
        return '1=1'
    else:
        # Convert subset_string to gison3dmap syntax
        # replace double quotes by square brackets
        s = subset_string
        p = re.compile(r'"(.*?)"')
        s = p.sub(r'[\1]', s)

        s = s.replace("'" , '"')
        s = s.replace('!=' , '<>')
        return s


def layers_commands(layers):
    """Projection commands for `layers` (top-to-bottom order) and the names of layers gison3dmap can't show"""
    commands, skipped = [], []
    # last defined layer is projected on top, so define them bottom to top
    for layer in layers[::-1]:
        try:
            layer_legend = get_layer_legend(layer)
        except AttributeError:
            layer_legend = None

        if isinstance(layer, QgsVectorLayer) and layer_legend:
            commands.append('DEFINELAYER ' + define_layer(layer))
            commands.append('LEGEND ' + layer_legend)
            commands.append('LAYERSQL ' + layer.name() + ', ' + get_layer_filter(layer))
        elif isinstance(layer, QgsRasterLayer) and layer_legend:
            commands.append('DEFINEGRID ' + layer.name() + ',' + layer_legend)
            commands.append('GRID ' + layer.name())
        else:
            skipped.append(layer.name())
    return commands, skipped


def theme_commands(project, feedback):
    """Apply each map theme in turn and yield (theme, file name, layer commands).

    The theme stays applied while the caller handles the yielded item; the
    previous layer state is restored before the next theme.
    """
    themes = project.mapThemeCollection()
    theme_names = themes.mapThemes()
    model = QgsLayerTreeModel(project.layerTreeRoot())
    for i, theme in enumerate(theme_names):
        if feedback.isCanceled():
            break
        feedback.pushInfo(theme)
        with utils.theme_applied(project, theme, model):
            layers = themes.mapThemeVisibleLayers(theme)
            commands, skipped = layers_commands(layers)
            for layer_name in skipped:
                feedback.pushWarning(
                    QCoreApplication.translate(
                        'gison3dmap', 'Camada não compatível com gison3dmap: '
                    )
                    + layer_name
                )
            yield theme, utils.file_name(theme), commands
        feedback.setProgress(100 * (i + 1) / len(theme_names))
