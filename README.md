#QGIS2GisOn3dMap

##Description
QGIS Python Plugin that works as a client for gison3dmap projection system.
Sends layers definitions writen in gison3dmap syntax and XML to a remote host, allowing to project QGIS map canvas
layers into a 3d scale model.

##Installation

Build the plugin zip from the repository root:

`python3 build.py`

This creates `dist/gison3dmap-<version>.zip`. In QGIS, use `Plugins > Manage and Install Plugins > Install from ZIP`.

**Note**: After instalation, make sure that the plugin is active in QGIS. Use `Plugin > Install and manage Plugins`
Search for gison3dmap and check the corresponding checkbox.

**Note 2**: To make installation easier and equal to all users, it's recommended the creation of a QGIS Plugins Repository.

##Usage

Once the plugin is installed, there will be a toolbar with all gison3dmap tools. If not visible, activate it in `View > Toolbars > gison3dmap`.

## Plugin Structure and functionality

### Structure
The plugin main structure is as explained below.  
```
gison3dmap/
|-- icons/
|-- tools/
```
```
gison3dmap/
|-- help/     --Server command help (.resx) used by the command dialog
|-- i18n/     --Translations
```

### Current functionality and limitations

The plugin is able to project the following QGIS **Vector Layers Renderers**:
- singleSymbol;
- categorizedSymbol;
- graduatedSymbol.

Which symbols are within the following group:
- simpleMarker;
- simpleLine;
- simpleFill.

**Note**: Although QGIS allow combining several symbols layer to draw a layer, gison3dmap only accpets one symbol. Therefore, in multi layered symbols, only the top one is used. 

The plugin is able to project the following QGIS **Raster Layers Renderers**:
- singlebandpseudocolor
- singlebandgray

#### Know Issues
- Dash patterns were not implemented;
- Vector data provider is hardcoded as Shapefiles, no other providers were implemented (e.g. PostgreSQL);
- Labels, labels buffers and labels background colors are are coded and cannot be set;
- QGIS Hatches are designed differently from gison3dmap hatches (while one prints a color with black patterns on top, the other prints the colored patterns). Therefore, symbols using hatches probably won't  look the same when projected;
