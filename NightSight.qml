import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window
ApplicationWindow {
 id: win; width: 1240; height: 790; minimumWidth: 620; minimumHeight: 480; visible: true; title: "NightSight 1.2.2"; color: "#0c121c"; flags: Qt.Window | Qt.FramelessWindowHint
 property var st: bridge.state
 property var monitorModel: []
 property var profileModel: []
 function syncModels() {
   if (JSON.stringify(monitorModel)!==JSON.stringify(st.monitors)) monitorModel=st.monitors
   if (JSON.stringify(profileModel)!==JSON.stringify(st.profiles)) profileModel=st.profiles
 }
 onStChanged: syncModels()
 Component.onCompleted: syncModels()
 property color accent: st.accent || "#70b9f1"
 property color accentText: Qt.lighter(accent, 1.35)
 property color ink: "#e8eff8"
 property color mutedInk: "#a8b7ca"
 property color surface: "#131e2c"
 property color borderInk: "#2a3a4f"
 property var orderedPages: [7, 0, 8, 1, 2, 3, 4, 5, 6]
 property var pageDescriptions: [
     "Tune the tone curve and color for the selected display.",
     "Save, load, and manage your display profiles.",
     "Manage connected monitors and check driver compatibility.",
     "Record and test your shortcuts.",
     "Manage appearance, startup, and backups.",
     "Inspect the display and shortcut engines.",
     "About NightShade and its display controls.",
     "Check your current setup and open the controls you use most.",
     "Tune the scope preset and shadow layer independently."
 ]
 function openPage(next) {
     page = next
     scroll.contentItem.contentY = 0
 }
 property int page: 7
 property bool compact: width < 850
 property bool advanced: false
 property var names: ["Enhancement", "Profiles", "Displays", "Hotkeys", "Settings", "Diagnostics", "About", "Overview", "LL Sight"]
 property var glyphs: [
     "M3 6 H21 M7 3 V9 M3 12 H21 M16 9 V15 M3 18 H21 M10 15 V21",
     "M4 3 H15 L20 8 V21 H4 Z M15 3 V8 H20 M8 12 H16 M8 16 H16",
     "M2 4 H22 V17 H2 Z M12 17 V21 M7 21 H17",
     "M2 6 H22 V18 H2 Z M6 10 H8 M10 10 H12 M14 10 H16 M18 10 H20 M6 14 H8 M10 14 H18",
     "M12 2 V5 M12 19 V22 M2 12 H5 M19 12 H22 M5 5 L7 7 M17 17 L19 19 M5 19 L7 17 M17 7 L19 5 M12 7 A5 5 0 1 0 12 17 A5 5 0 1 0 12 7",
     "M2 12 H6 L9 4 L14 20 L17 12 H22",
     "M12 2 A10 10 0 1 0 12 22 A10 10 0 1 0 12 2 M12 10 V17 M12 6 V7",
     "M3 3 H10 V10 H3 Z M14 3 H21 V10 H14 Z M3 14 H10 V21 H3 Z M14 14 H21 V21 H14 Z",
     "M2 12 Q12 1 22 12 Q12 23 2 12 Z M12 8 A4 4 0 1 0 12 16 A4 4 0 1 0 12 8"
 ]
 property var controlIcons: ({
     "Shadow lift": "M3 19 H21 M5 15 L12 8 L19 15 M12 8 V3",
     "Reduce haze": "M3 7 H20 M6 12 H22 M3 17 H17",
     "Reduce lamp glare": "M9 18 H15 M10 21 H14 M8 14 A6 6 0 1 1 16 14 L15 16 H9 Z",
     "Scope shadow lift": "M3 12 Q12 3 21 12 Q12 21 3 12 Z M12 8 V16 M8 12 H16",
     "Cool tint": "M12 2 V22 M3 7 L21 17 M3 17 L21 7 M9 4 L12 7 L15 4 M9 20 L12 17 L15 20",
     "Scope strength": "M4 20 H20 M5 16 V12 M10 16 V9 M15 16 V6 M20 16 V3",
     "Restore all displays": "M4 11 A8 8 0 1 1 6 18 M4 5 V11 H10",
     "Select display": "M2 4 H22 V17 H2 Z M12 17 V21 M7 21 H17"
 })
 property var pointerHelp: null
 property var keyboardHelp: null
 readonly property string helpText: pointerHelp ? pointerHelp.message
     : keyboardHelp ? keyboardHelp.message
     : "Point to a control to see what it does."
 property var helpDescriptions: ({
     "Select display": "Choose the monitor that receives display adjustments.",
     "Enable": "Apply the selected display’s current adjustments.",
     "Disable": "Turn off adjustments and restore the selected display.",
     "Restore all displays": "Restore the original color response on every display adjusted by NightSight.",
     "Compact": "Switch to a smaller window with an icon-only sidebar.",
     "Expand": "Return to the full-size workspace.",
     "Minimize": "Minimize the NightSight window.",
     "Maximize or restore": "Switch between maximized and windowed sizes.",
     "Close": "Restore the original display curves and close NightSight.",
     "Enhancement mode": "Choose the base color and tone adjustment for the selected display.",
     "Preset intensity": "Load a starting strength for the selected enhancement mode.",
     "Gamma": "Raise dark and middle tones while keeping black and white fixed.",
     "Brightness": "Raise brightness mainly through the middle of the tone curve.",
     "Contrast": "Change the separation between dark and bright tones around the midpoint.",
     "Shadows": "Lift darker tones more than bright tones.",
     "Green intensity": "Control the green color bias in Green tint mode.",
     "Master intensity": "Blend the full enhancement with the original display response.",
     "Clarity intensity": "Set how strongly Clear Vision changes the tone curve.",
     "Color protection": "Reduce the strength of color tinting.",
     "Curve shadows": "Raise or lower the shadow section of the tone curve.",
     "Curve midtones": "Raise or lower the middle section of the tone curve.",
     "Curve highlights": "Raise or lower the highlight section of the tone curve.",
     "Vision 3 strength": "Add extra lift to darker tones.",
     "Combine with Clear Vision 3.0": "Layer Clear Vision on top of the selected enhancement.",
     "Advanced tone controls": "Show the detailed tone curve and color-protection controls.",
     "Hide advanced controls": "Collapse the detailed tone curve and color-protection controls.",
     "Shadow lift": "Brighten detail in dark areas while leaving bright areas alone.",
     "Reduce haze": "Deepen lower midtones to reduce a washed-out look.",
     "Reduce lamp glare": "Dim the brightest tones, including bright lamps and HUD elements.",
     "Scope shadow lift": "Adjust how strongly the LL Scope preset lifts shadows.",
     "Cool tint": "Control the blue-green color bias in the LL Scope preset.",
     "Scope strength": "Blend the LL Scope preset with the original display response.",
     "Combine with": "Choose the base effect that Shadow Controls will adjust.",
     "Apply shadow controls": "Apply the shadow layer with the selected base effect.",
     "Disable shadow controls": "Turn off the shadow layer and keep its base effect when one is selected.",
     "Enable scope preset": "Apply the LL Scope preset to the selected display.",
     "Use Enhancement settings": "Switch the base effect back to your Enhancement settings.",
     "Profile": "Choose a saved set of display adjustments.",
     "Input engine": "Choose how NightSight listens for global shortcuts.",
     "Legacy dialog theme": "Change the colors used in the separate settings dialogs.",
     "Autosave profiles": "Save changes automatically to the currently loaded profile.",
     "Temporary boost": "Temporarily increase visibility on the active display.",
     "Clear Vision controls": "Open the detailed Clear Vision adjustments.",
     "Reset adjustments": "Return the Enhancement adjustments to their defaults.",
     "Undo": "Restore the previous set of Enhancement values.",
     "Redo": "Reapply the most recently undone Enhancement change.",
     "A/B toggle": "Switch between the adjusted and original display response.",
     "Record shortcuts": "Change the global toggle and emergency restore keys.",
     "Test hotkeys": "Check whether your configured shortcuts are being received.",
     "Retry registration": "Reconnect the configured global shortcuts.",
     "Boost shortcut": "Change the shortcut for temporary boost.",
     "Accent color": "Choose the interface accent color.",
     "Backup settings": "Save a copy of your NightSight settings.",
     "Recover backup": "Load NightSight settings from a backup.",
     "Launch with Windows": "Configure whether NightSight opens when you sign in.",
     "Minimize to tray": "Hide the window while NightSight remains available in the system tray.",
     "New": "Create a profile from a fresh set of adjustments.",
     "Save": "Save the current Enhancement settings to the selected profile.",
     "Save as": "Save the current Enhancement settings as a new named profile.",
     "Load": "Apply the selected profile’s saved settings.",
     "Rename": "Change the name of the selected profile.",
     "Delete": "Remove the selected saved profile.",
     "Import": "Load a profile from a file.",
     "Export": "Save the current configuration to a file.",
     "Favorite": "Mark the selected profile for quick access.",
     "Description": "Edit the description of the selected profile.",
     "Application rule": "Associate the selected profile with an application.",
     "Profile shortcut": "Set a keyboard shortcut to load the selected profile.",
     "Identify display": "Show a marker on the selected monitor.",
     "Refresh displays": "Rescan the connected monitors.",
     "Compatibility test": "Check whether the selected monitor accepts display adjustments.",
     "Hardware / grayscale": "Open information about monitor controls and grayscale.",
     "Calibration wizard": "Open the display calibration walkthrough.",
     "Restore all": "Restore the original color response on all adjusted monitors.",
     "Open diagnostic log": "Open the NightSight diagnostic log."
 })
 function describe(label) { return helpDescriptions[label] || "" }

 Repeater { model: [Qt.LeftEdge,Qt.RightEdge,Qt.TopEdge,Qt.BottomEdge]; Item { required property var modelData; z: 100; visible: win.visibility !== Window.Maximized; x: modelData===Qt.RightEdge ? win.width-5 : 0; y: modelData===Qt.BottomEdge ? win.height-5 : 0; width: modelData===Qt.LeftEdge || modelData===Qt.RightEdge ? 5 : win.width; height: modelData===Qt.TopEdge || modelData===Qt.BottomEdge ? 5 : win.height; MouseArea { anchors.fill: parent; cursorShape: parent.modelData===Qt.LeftEdge || parent.modelData===Qt.RightEdge ? Qt.SizeHorCursor : Qt.SizeVerCursor; onPressed: win.startSystemResize(parent.modelData) } } }
 onClosing: function(event) { event.accepted = bridge.shutdown(); if(event.accepted) Qt.quit() }
 component HelpHint: Item {
     id: tip
     anchors.fill: parent
     property string message: ""
     readonly property bool focused: parent !== null && parent.activeFocus === true
     onFocusedChanged: {
         if (focused && message) win.keyboardHelp = tip
         else if (win.keyboardHelp === tip) win.keyboardHelp = null
     }
     readonly property bool hovered: parent !== null && parent.hovered === true
     onHoveredChanged: {
         if (hovered && message) win.pointerHelp = tip
         else if (win.pointerHelp === tip) win.pointerHelp = null
     }
     Component.onDestruction: {
         if (win && win.pointerHelp === tip) win.pointerHelp = null
         if (win && win.keyboardHelp === tip) win.keyboardHelp = null
     }
 }
 component Txt: Label { color: win.ink; font.pixelSize: 14; font.family: "Segoe UI" }
 component Muted: Txt { color: win.mutedInk; font.pixelSize: 12 }
 component Btn: Button {
     id: b
     property bool primary: false
     property string help: win.describe(Accessible.name || text)
     HelpHint { message: b.help }
     implicitHeight: 38
     leftPadding: 14
     rightPadding: 14
     hoverEnabled: true
     font.pixelSize: 13
     contentItem: Text {
         text: b.text
         color: !b.enabled ? "#8998ac" : b.primary ? "#0a1520" : win.ink
         font: b.font
         horizontalAlignment: Text.AlignHCenter
         verticalAlignment: Text.AlignVCenter
         elide: Text.ElideRight
     }
     background: Rectangle {
         radius: 7
         color: !b.enabled ? "#17212e" : b.primary ? win.accentText : b.pressed ? "#26394f" : b.hovered ? "#213247" : "#172433"
         border.color: b.activeFocus ? win.accentText : b.primary && b.enabled ? win.accentText : win.borderInk
     }
 }
 component Panel: Rectangle { color: win.surface; radius: 10; border.color: win.borderInk; Layout.fillWidth: true }
 component LLCard: Pane {
     Layout.fillWidth: true
     Layout.fillHeight: true
     padding: 16
     background: Rectangle { color: win.surface; radius: 10; border.color: win.borderInk }
 }
 component LLAdjustment: RowLayout {
     id: adjustment
     required property string label
     required property int settingValue
     required property string sliderName
     signal moved(int newValue)
     Layout.fillWidth: true
     spacing: 12

     HelpHint { parent: slider; message: win.describe(adjustment.label) }
     RowLayout {
         Layout.fillWidth: false
         Layout.preferredWidth: win.compact ? 132 : 154
         spacing: 6
         ShapeIcon {
             path: win.controlIcons[adjustment.label] || ""
             ink: win.mutedInk
             scale: 0.72
         }
         Txt { text: adjustment.label; Layout.fillWidth: true; wrapMode: Text.Wrap }
     }
     Slider {
         id: slider
         hoverEnabled: true
         objectName: adjustment.sliderName
         Layout.fillWidth: true
         implicitHeight: 28
         implicitWidth: 130
         from: 0
         to: 100
         stepSize: 1
         value: adjustment.settingValue
         onMoved: adjustment.moved(Math.round(value))
         Accessible.name: adjustment.label
         background: Rectangle {
             x: slider.leftPadding
             y: slider.topPadding + (slider.availableHeight - height) / 2
             width: slider.availableWidth
             height: 4
             radius: 2
             color: "#353b50"
             Rectangle {
                 width: slider.visualPosition * parent.width
                 height: parent.height
                 radius: 2
                 color: win.accent
             }
         }
         handle: Rectangle {
             x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
             y: slider.topPadding + (slider.availableHeight - height) / 2
             width: 14
             height: 14
             radius: 7
             color: win.accent
             border.color: slider.activeFocus ? "#f4efff" : "transparent"
         }
     }
     Muted {
         text: Math.round(slider.value) + "%"
         Layout.preferredWidth: 40
         horizontalAlignment: Text.AlignRight
     }
 }
 component Pick: ComboBox {
 id: p
 property string help: ""
 HelpHint { message: p.help }
 Layout.fillWidth: true; implicitHeight: 42; hoverEnabled: true
 contentItem: Text { text: p.displayText; color: win.ink; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight; leftPadding: 12; rightPadding: 34 }
 indicator: ShapeIcon {
     x: p.width - 29
     y: (p.height - height) / 2
     path: p.popup.visible ? "M6 14 L12 8 L18 14" : "M6 9 L12 15 L18 9"
     ink: win.mutedInk
 }
 background: Rectangle { color: p.hovered ? "#213247" : "#172433"; radius: 7; border.color: p.activeFocus ? win.accentText : win.borderInk }
 delegate: ItemDelegate {
     id: option
     required property string modelData
     required property int index
     objectName: p.objectName + "_option_" + index
     width: menu.availableWidth - (menuList.contentHeight > menuList.height ? 10 : 0)
     height: 48
     hoverEnabled: true
     highlighted: p.highlightedIndex === index
     contentItem: Text {
         id: caption
         text: option.modelData
         color: win.ink
         wrapMode: Text.Wrap
         verticalAlignment: Text.AlignVCenter
     }
     background: Rectangle {
         radius: 6
         color: option.hovered || option.highlighted ? "#263a50" : "transparent"
     }
 }
 popup: Popup {
     id: menu
     y: p.height + 4
     width: p.width
     padding: 6
     height: Math.min(p.count * 48 + topPadding + bottomPadding, win.height - 24, 336)
     margins: 8
     contentItem: ListView {
         id: menuList
         objectName: p.objectName + "_choices"
         clip: true
         model: p.delegateModel
         currentIndex: p.highlightedIndex
         boundsBehavior: Flickable.StopAtBounds
         ScrollBar.vertical: DarkBar {}
     }
     background: Rectangle { color: win.surface; border.color: win.borderInk; radius: 8 }
 }
 }
 component DarkBar: ScrollBar { policy: ScrollBar.AsNeeded; implicitWidth: 9; contentItem: Rectangle { implicitWidth: 6; radius: 3; color: "#4b435b" }
 background: Rectangle { color: "#141419"; radius: 4 } }
 component Metric: Rectangle { id: metric; property string label; property string detail; Layout.fillWidth: true; Layout.preferredHeight: 94; color: win.surface; radius: 10; border.color: win.borderInk; ColumnLayout { anchors.fill: parent; anchors.margins: 14; Muted { text: metric.label } Txt { text: metric.detail; font.pixelSize: 18; font.bold: true; Layout.fillWidth: true; elide: Text.ElideRight } } }
 component ActionGrid: GridLayout { id: ag; property var actions: []; columns: win.compact ? 2 : 3; Layout.fillWidth: true; rowSpacing: 8; columnSpacing: 8; Repeater { model: ag.actions; Btn { required property var modelData; text: modelData[0]; Layout.fillWidth: true; onClicked: bridge.action(modelData[1]) } } }
 ColumnLayout { anchors.fill: parent; spacing: 0
  Rectangle {
   Layout.fillWidth: true
   Layout.preferredHeight: 54
   color: "#131e2c"
   RowLayout {
    anchors.fill: parent
    anchors.leftMargin: 16
    anchors.rightMargin: 12
    spacing: 8
    Image { source: "NightSight.png"; fillMode: Image.PreserveAspectFit; mipmap: true; Layout.preferredWidth: 28; Layout.preferredHeight: 28 }
    Txt { text: "NightSight"; font.bold: true; font.pixelSize: 18 }
    Item {
        Layout.fillWidth: true
        Layout.fillHeight: true
        DragHandler { target: null; onActiveChanged: if (active) win.startSystemMove() }
        TapHandler { onDoubleTapped: win.visibility === Window.Maximized ? win.showNormal() : win.showMaximized() }
    }
    Btn {
        text: win.compact ? "Expand" : "Compact"
        onClicked: {
            const wasCompact = win.compact
            win.showNormal()
            win.width = wasCompact ? 1240 : 690
            win.height = wasCompact ? 790 : 650
        }
    }
    Btn { text: "−"; Accessible.name: "Minimize"; Layout.preferredWidth: 36; onClicked: win.showMinimized() }
    Btn { text: "□"; Accessible.name: "Maximize or restore"; Layout.preferredWidth: 36; onClicked: win.visibility === Window.Maximized ? win.showNormal() : win.showMaximized() }
    Btn { text: "×"; Accessible.name: "Close"; Layout.preferredWidth: 36; onClicked: win.close() }
   }
   Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: win.borderInk }
  }

  RowLayout {
   Layout.fillWidth: true
   Layout.fillHeight: true
   spacing: 0
   Rectangle {
    Layout.preferredWidth: win.compact ? 58 : 188
    Layout.fillHeight: true
    color: "#101926"
    Rectangle { anchors.right: parent.right; height: parent.height; width: 1; color: win.borderInk }
    ColumnLayout {
     anchors.fill: parent
     anchors.margins: win.compact ? 6 : 10
     anchors.topMargin: 13
     spacing: 4
     Repeater {
      model: win.orderedPages
      Button {
       id: nav
       required property int modelData
       readonly property bool selected: win.page === modelData
       objectName: "nav_" + modelData
       Layout.fillWidth: true
       Layout.preferredHeight: win.height < 590 ? 34 : 42
       hoverEnabled: true
       Accessible.name: win.names[modelData]
       HelpHint { message: win.pageDescriptions[nav.modelData] }
       onClicked: win.openPage(modelData)
       background: Rectangle {
           radius: 6
           color: nav.selected ? "#21364b" : nav.hovered ? "#1a2a3d" : "transparent"
           border.color: nav.activeFocus ? win.accentText : "transparent"
           Rectangle {
               visible: nav.selected
               x: 0; y: 7; width: 3; height: parent.height - 14; radius: 1
               color: win.accentText
           }
       }
       contentItem: RowLayout {
           spacing: 10
           Item { visible: win.compact; Layout.fillWidth: true }
           ShapeIcon { path: win.glyphs[nav.modelData]; ink: nav.selected ? win.accentText : win.mutedInk }
           Txt { visible: !win.compact; text: win.names[nav.modelData]; font.weight: nav.selected ? Font.DemiBold : Font.Normal }
           Item { Layout.fillWidth: true }
       }
       ToolTip.visible: nav.hovered && win.compact
       ToolTip.text: win.names[nav.modelData]
      }
     }
     Item { Layout.fillHeight: true }
    }
   }

   ColumnLayout {
    Layout.fillWidth: true
    Layout.fillHeight: true
    spacing: 0

    ColumnLayout {
     Layout.fillWidth: true
     Layout.margins: 18
     Layout.bottomMargin: 12
     spacing: 5
     Txt { text: win.names[win.page]; font.pixelSize: win.compact ? 24 : 29; font.weight: Font.DemiBold }
     Muted {
         visible: !win.compact
         text: win.pageDescriptions[win.page]
         font.pixelSize: 13
         Layout.fillWidth: true
         elide: Text.ElideRight
     }
    }
    Pane {
     Layout.fillWidth: true
     Layout.leftMargin: 18
     Layout.rightMargin: 18
     Layout.bottomMargin: 12
     padding: 9
     background: Rectangle { color: win.surface; border.color: win.borderInk; radius: 9 }
     contentItem: RowLayout {
         spacing: 9
         ShapeIcon { path: win.controlIcons["Select display"]; ink: win.mutedInk; visible: !win.compact }
         Muted { text: "Display"; visible: !win.compact }
         Pick {
             objectName: "monitorPicker"
             model: win.monitorModel
             currentIndex: st.monitor
             Accessible.name: "Select display"
             help: win.describe("Select display")
             onActivated: bridge.select("monitor", st.monitorIds[currentIndex])
         }
         Btn {
             text: st.active ? "Disable" : "Enable"
             primary: !st.active && st.monitor >= 0
             enabled: st.monitor >= 0
             onClicked: bridge.action("toggle")
         }
     }
    }

    ScrollView {
     id: scroll
     Layout.fillWidth: true
     Layout.fillHeight: true
     clip: true
     contentWidth: availableWidth
     ScrollBar.vertical: DarkBar {}
     ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
     ColumnLayout { id: content; width: scroll.availableWidth; spacing: 12
     ColumnLayout { visible: win.page===0; Layout.fillWidth: true; Layout.leftMargin: 18; Layout.rightMargin: 18; spacing: 12
      Panel { Layout.preferredHeight: 142; ColumnLayout { anchors.fill: parent; anchors.margins: 14; RowLayout { Txt { text: "Tone response"; font.bold: true }
Item { Layout.fillWidth: true }
Muted { text: "Requested curve" } }
Canvas { id: graph; Layout.fillWidth: true; Layout.fillHeight: true; property var points: st.curve; onPointsChanged: requestPaint(); onWidthChanged: requestPaint(); onHeightChanged: requestPaint(); onPaint: { var c=getContext("2d"); c.reset(); c.strokeStyle="#272530"; c.lineWidth=1; for(var i=0;i<5;i++){c.beginPath();c.moveTo(0,height*i/4);c.lineTo(width,height*i/4);c.stroke();c.beginPath();c.moveTo(width*i/4,0);c.lineTo(width*i/4,height);c.stroke()} c.strokeStyle=win.accent; c.lineWidth=2; c.beginPath(); for(var j=0;j<points.length;j++){var x=j*width/(points.length-1),y=(1-points[j])*height; if(j===0)c.moveTo(x,y);else c.lineTo(x,y)} c.stroke() } }
RowLayout { Muted { text: "Shadows" }
Item { Layout.fillWidth: true }
Muted { text: "Midtones" }
Item { Layout.fillWidth: true }
Muted { text: "Highlights" } } } }
      Muted { text: "ENHANCEMENT MODE" }
      Pick { help: win.describe("Enhancement mode"); model: ["Custom","Gamma boost","Shadow boost","Green tint","Clear Vision"]; currentIndex: model.indexOf(st.mode); displayText: currentIndex >= 0 ? currentText : st.mode; onActivated: bridge.select("mode",currentText) }
      Muted { text: "PRESET INTENSITY" }
      Pick { help: win.describe("Preset intensity"); model: ["Custom","Low","Medium","High"]; currentIndex: model.indexOf(st.level || "Custom"); onActivated: bridge.select("level",currentText) }
      Txt { text: "Display adjustments"; font.bold: true; font.pixelSize: 18 }
      Repeater { model: st.controls.length; RowLayout { required property int index; property var entry: st.controls[index]; visible: !entry.advanced || win.advanced; enabled: entry.enabled; Layout.fillWidth: true; spacing: 10; Txt { text: entry.name; Layout.preferredWidth: win.compact ? 110 : 155; elide: Text.ElideRight }
HelpHint { parent: sl; message: win.describe(entry.name) }
HelpHint { parent: field; message: "Enter a value. " + win.describe(entry.name) }
Slider { id: sl; hoverEnabled: true; objectName: "slider_"+entry.name; implicitHeight: 36; Layout.fillWidth: true; from: entry.lo; to: entry.hi; stepSize: 1; value: entry.value; onMoved: bridge.adjust(entry.name,Math.round(value)); background: Rectangle { x: sl.leftPadding; y: sl.topPadding+sl.availableHeight/2-2; width: sl.availableWidth; height: 4; radius: 2; color: "#302d3a"; Rectangle { width: sl.visualPosition*parent.width; height: 4; radius: 2; color: win.accent } }
handle: Rectangle { x: sl.leftPadding+sl.visualPosition*(sl.availableWidth-width); y: sl.topPadding+sl.availableHeight/2-height/2; width: 15; height: 15; radius: 8; color: win.accent } }
TextField { id: field; hoverEnabled: true; objectName: "input_"+entry.name; Layout.preferredWidth: 76; selectByMouse: true; color: "#eeeef4"; horizontalAlignment: Text.AlignHCenter; validator: IntValidator { bottom: entry.lo; top: entry.hi }
Component.onCompleted: text = String(entry.value)
property int currentValue: entry.value
onCurrentValueChanged: if (!activeFocus) text = String(currentValue)
onEditingFinished: {
    if (acceptableInput && Number(text) !== currentValue)
        bridge.adjust(entry.name, Number(text))
    text = String(currentValue)
}
Keys.onEscapePressed: text = String(currentValue)
background: Rectangle { color: "#161a25"; radius: 6; border.color: field.activeFocus ? win.accent : "#363c51" } }
Btn { text: "↺"; help: "Reset " + entry.name + " to its default."; Layout.preferredWidth: 38; onClicked: bridge.adjust(entry.name,entry.default) } } }
      Btn { text: win.advanced ? "Hide advanced controls" : "Advanced tone controls"; Layout.fillWidth: true; onClicked: win.advanced=!win.advanced }
      CheckBox { hoverEnabled: true; palette.highlight: win.accent; palette.base: "#17171e"; text: "Combine with Clear Vision 3.0"; HelpHint { message: win.describe("Combine with Clear Vision 3.0") } checked: st.layer; palette.windowText: "#eeeef4"; onClicked: bridge.select("layer",String(checked)) }
      ActionGrid { actions: [["Clear Vision controls","clarity_settings"],["Reset adjustments","reset_values"],["Undo","undo"],["Redo","redo"],["Temporary boost","boost"],["A/B toggle","toggle_all"]] }
Muted { text: st.clip }
     }
     ColumnLayout { visible: win.page===1; Layout.fillWidth: true; Layout.margins: 18; spacing: 12; Txt { text: "Profile library"; font.bold: true; font.pixelSize: 19 } Pick { help: win.describe("Profile"); model: win.profileModel; currentIndex: st.profile; onActivated: bridge.select("profile",String(currentIndex)) }
Muted { text: st.profileStatus; wrapMode: Text.Wrap; Layout.fillWidth: true }
Txt { text: "Manage selected profile"; font.bold: true; font.pixelSize: 18 }
ActionGrid { actions: [["New","new_profile"],["Save","save_profile"],["Save as","save_as"],["Load","load_profile"],["Rename","rename_profile"],["Delete","delete_profile"],["Import","import_profile"],["Export","export_profile"],["Favorite","favorite"],["Description","description"],["Application rule","app_rule"],["Profile shortcut","profile_shortcut"]] } }
     ColumnLayout { visible: win.page===2; Layout.fillWidth: true; Layout.margins: 18; spacing: 12
Txt { text: "Connected displays"; font.bold: true; font.pixelSize: 19 }
Repeater { model: win.monitorModel; Btn { required property int index; required property string modelData; Layout.fillWidth: true; implicitHeight: 58; text: (index===st.monitor ? "●  " : "○  ")+modelData; onClicked: bridge.select("monitor",st.monitorIds[index]) } }
Txt { text: "Display tools"; font.bold: true; font.pixelSize: 18 }
ActionGrid { actions: [["Identify display","identify_display"],["Refresh displays","refresh_displays"],["Compatibility test","probe"],["Hardware / grayscale","hardware"],["Calibration wizard","calibrate"],["Restore all","restore_all"]] } }
     ColumnLayout { visible: win.page===3; Layout.fillWidth: true; Layout.margins: 18; spacing: 12; Txt { text: "Input engine"; font.bold: true; font.pixelSize: 19 } Pick { help: win.describe("Input engine"); model: ["Standard","Key-state polling"]; currentIndex: model.indexOf(st.backend); onActivated: bridge.select("backend",currentText) }
Txt { text: "Configured shortcuts"; font.bold: true; font.pixelSize: 18 }
Muted { text: "Global toggle: " + (st.keys ? st.keys[0] : "Home") }
Muted { text: "Emergency restore: " + (st.keys ? st.keys[1] : "") }
Muted { text: "Next configuration: " + (st.nextKey || "Unassigned") }
Muted { text: "Previous configuration: " + (st.previousKey || "Unassigned") }
Muted { text: st.shortcut }
Muted { text: st.test || "" }
Muted { text: st.health; wrapMode: Text.Wrap; Layout.fillWidth: true }
ActionGrid { actions: [["Record shortcuts","hotkey_settings"],["Test hotkeys","test_hotkeys"],["Retry registration","retry_hotkeys"],["Boost shortcut","boost_shortcut"]] } }
     ColumnLayout { visible: win.page===4; Layout.fillWidth: true; Layout.margins: 18; Muted { text: "Legacy dialog theme" }
Pick { help: win.describe("Legacy dialog theme"); model: ["Dark","True black","Light"]; currentIndex: model.indexOf(st.theme); onActivated: bridge.select("theme",currentText) }
CheckBox { hoverEnabled: true; palette.highlight: win.accent; palette.base: "#17171e"; text: "Autosave profiles"; HelpHint { message: win.describe("Autosave profiles") } checked: st.autosave; palette.windowText: "#eeeef4"; onClicked: bridge.select("autosave",String(checked)) }
ActionGrid { actions: [["Accent color","pick_accent"],["Backup settings","backup"],["Recover backup","recover"],["Launch with Windows","startup"],["Minimize to tray","hide"]] }
Muted { text: "Portable mode: launch with --portable or create portable.flag beside the executable."; wrapMode: Text.Wrap; Layout.fillWidth: true } }
     ColumnLayout { visible: win.page===5; Layout.fillWidth: true; Layout.margins: 18; Txt { text: "System health"; font.bold: true; font.pixelSize: 19 }
Txt { text: st.diagnostics; wrapMode: Text.Wrap; Layout.fillWidth: true }
Btn { text: "Open diagnostic log"; onClicked: bridge.action("logs") } }
     ColumnLayout {
         visible: win.page === 6
         Layout.fillWidth: true
         Layout.margins: 18
         LLCard {
             contentItem: ColumnLayout {
                 spacing: 12
                 RowLayout {
                     spacing: 16
                     Image {
                         source: "NightSight.png"
                         fillMode: Image.PreserveAspectFit
                         mipmap: true
                         Layout.preferredWidth: 72
                         Layout.preferredHeight: 72
                     }
                     ColumnLayout {
                         spacing: 4
                         Txt { objectName: "aboutProductName"; text: "NightShade"; font.pixelSize: 26; font.weight: Font.DemiBold }
                         Muted { text: "Display enhancement for Windows"; font.pixelSize: 13 }
                     }
                 }
                 Txt {
                     objectName: "aboutProductDescription"
                     text: "NightShade helps you tune visibility in low-light scenes. Adjust shadow detail, haze, and highlight glare for each display, then save configurations you can switch between with global shortcuts."
                     wrapMode: Text.WordWrap
                     Layout.fillWidth: true
                 }
                 Muted {
                     text: "NightShade applies adjustments at the display level. SDR mode is recommended."
                     wrapMode: Text.WordWrap
                     Layout.fillWidth: true
                 }
             }
         }
     }
     ColumnLayout { visible: win.page===7; Layout.fillWidth: true; Layout.margins: 18; spacing: 14
       Txt { text: "Current setup"; font.pixelSize: 19; font.weight: Font.DemiBold }
       GridLayout { columns: win.compact ? 1 : 2; Layout.fillWidth: true; Metric { label: "DISPLAY ENGINE"; detail: st.active ? "Active" : "Standby" } Metric { label: "CONNECTED DISPLAYS"; detail: String(st.monitors.length) } Metric { label: "INPUT BACKEND"; detail: st.backend } Metric { label: "SELECTED PROFILE"; detail: st.profiles[st.profile] || "None" } }
       ActionGrid { actions: [["Temporary boost","boost"]] }
       RowLayout {
           Layout.fillWidth: true
           Btn { text: "Enhancement"; Layout.fillWidth: true; onClicked: win.openPage(0) }
           Btn { text: "LL Sight"; Layout.fillWidth: true; onClicked: win.openPage(8) }
       }
     }
     GridLayout {
         visible: win.page === 8
         columns: width >= 890 ? 2 : 1
         columnSpacing: 12
         rowSpacing: 12
         Layout.fillWidth: true
         Layout.margins: 18
         readonly property bool shadowsActive: st.active &&
             ["shadows", "enhancement_shadows", "scope_shadows"].includes(st.llMode)
         readonly property bool scopeActive: st.active &&
             ["scope", "scope_shadows"].includes(st.llMode)
         id: llPage

         LLCard {
             Layout.preferredWidth: 420
             Layout.alignment: Qt.AlignTop
             contentItem: ColumnLayout {
                 spacing: 8
                 RowLayout {
                     Layout.fillWidth: true
                     Txt { text: "Shadow Controls"; font.pixelSize: 19; font.bold: true }
                     Item { Layout.fillWidth: true }
                     Muted { text: llPage.shadowsActive ? "Active" : "Off"; color: llPage.shadowsActive ? "#72e2ac" : "#a4adbf" }
                 }
                 RowLayout {
                     Layout.fillWidth: true
                     Muted { text: "Combine with" }
                     Pick {
                         id: shadowBase
                         help: win.describe("Combine with")
                         objectName: "llShadowBase"
                         model: ["Shadow controls only", "Enhancement settings", "LL Scope preset"]
                         currentIndex: st.llBase
                         onActivated: bridge.select("ll_base", String(currentIndex))
                     }
                 }
                 Repeater {
                     model: st.llControls.length
                     LLAdjustment {
                         required property int index
                         label: st.llControls[index].name
                         settingValue: st.llControls[index].value
                         sliderName: "llSlider_" + index
                         onMoved: value => bridge.adjust_ll(index, value)
                     }
                 }
                 Flow {
                     Layout.fillWidth: true
                     spacing: 8
                     Btn {
                         objectName: "applyLlShadows"
                         readonly property string activeMode: ["shadows", "enhancement_shadows", "scope_shadows"][shadowBase.currentIndex] || ""
                         text: "Apply shadow controls"
                         primary: true
                         enabled: st.monitor >= 0 && !(st.active && st.llMode === activeMode)
                         onClicked: bridge.action(["ll_shadows", "ll_mix_enhancement", "ll_mix_scope"][shadowBase.currentIndex])
                     }
                     Btn {
                         objectName: "disableLlShadows"
                         text: "Disable shadow controls"
                         enabled: llPage.shadowsActive
                         onClicked: bridge.action("ll_disable_shadows")
                     }
                 }
             }
         }

         LLCard {
             Layout.preferredWidth: 420
             Layout.alignment: Qt.AlignTop
             contentItem: ColumnLayout {
                 spacing: 8
                 RowLayout {
                     Layout.fillWidth: true
                     Txt { text: "LL Scope Preset"; font.pixelSize: 19; font.bold: true }
                     Item { Layout.fillWidth: true }
                     Muted { text: llPage.scopeActive ? "Active" : "Off"; color: llPage.scopeActive ? "#72e2ac" : "#a4adbf" }
                 }
                 Flow {
                     Layout.fillWidth: true
                     spacing: 8
                     Btn {
                         objectName: "applyLlSight"
                         text: "Enable scope preset"
                         enabled: st.monitor >= 0 && !llPage.scopeActive
                         onClicked: bridge.action("ll_sight")
                     }
                     Btn {
                         text: "Use Enhancement settings"
                         visible: st.llMode !== ""
                         onClicked: bridge.action(st.llMode === "scope_shadows" ? "ll_mix_enhancement" : "ll_enhancement")
                     }
                 }
                 Repeater {
                     model: st.llScopeControls.length
                     LLAdjustment {
                         required property int index
                         label: st.llScopeControls[index].name
                         settingValue: st.llScopeControls[index].value
                         sliderName: "llScopeSlider_" + index
                         onMoved: value => bridge.adjust_scope(index, value)
                     }
                 }
             }
         }
     }
      Item { Layout.preferredHeight: 10 }
     }
    }
   }
  }

  Rectangle {
   Layout.fillWidth: true
   Layout.preferredHeight: win.compact ? 78 : 66
   color: "#131e2c"
   Rectangle { width: parent.width; height: 1; color: win.borderInk }
   ColumnLayout {
       anchors.fill: parent
       anchors.leftMargin: 15
       anchors.rightMargin: 12
       anchors.topMargin: 4
       anchors.bottomMargin: 5
       spacing: 2
       RowLayout {
           Layout.fillWidth: true
           spacing: 10
           Rectangle { width: 7; height: 7; radius: 4; color: st.active ? "#72e2ac" : "#8191a7" }
           Txt { text: st.active ? "Active" : "Standby"; font.pixelSize: 12 }
           Muted { text: st.status; Layout.fillWidth: true; elide: Text.ElideRight }
           Btn { text: "Restore all displays"; implicitHeight: 30; onClicked: bridge.action("restore_all") }
       }
       Muted {
           objectName: "contextHelp"
           text: win.helpText
           Layout.fillWidth: true
           Layout.fillHeight: true
           verticalAlignment: Text.AlignVCenter
           wrapMode: win.compact ? Text.WordWrap : Text.NoWrap
           maximumLineCount: win.compact ? 2 : 1
           elide: Text.ElideRight
       }
   }
  }
 }
}
