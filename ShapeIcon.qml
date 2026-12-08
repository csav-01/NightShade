import QtQuick
import QtQuick.Shapes
Item { id: root; property string path; property color ink; implicitWidth: 24; implicitHeight: 24; Shape { anchors.fill: parent; ShapePath { strokeColor: root.ink; strokeWidth: 1.6; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin; PathSvg { path: root.path } } } }
