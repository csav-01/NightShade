import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia

ApplicationWindow {
    id: win
    visible: true
    width: 1040
    height: 680
    minimumWidth: 540
    minimumHeight: 360
    title: "NightSight LL Sight Live Preview"
    color: "#10141d"
    property string status: "Waiting for capture…"

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 12
        spacing: 10

        RowLayout {
            Layout.fillWidth: true
            Switch { id: filter; text: "LL Sight"; checked: true; palette.windowText: "#e8edf6" }
            Label { text: "Strength"; color: "#e8edf6" }
            Slider { id: strength; from: 0; to: 1; value: 0.8; Layout.fillWidth: true }
            Label { text: win.status; color: "#bdcbe1" }
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Rectangle { anchors.fill: parent; color: "black" }

            VideoOutput {
                id: video
                objectName: "captureVideo"
                anchors.fill: parent
                fillMode: VideoOutput.PreserveAspectFit
            }

            ShaderEffectSource {
                id: frameTexture
                sourceItem: video
                hideSource: filter.checked
                visible: false
            }

            ShaderEffect {
                anchors.fill: parent
                visible: filter.checked
                property var source: frameTexture
                property real amount: filter.checked ? strength.value : 0
                fragmentShader: "ll_preview.qsb"
            }
        }
    }
}


