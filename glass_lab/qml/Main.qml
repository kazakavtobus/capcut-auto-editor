import QtQuick
import QtQuick.Window
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes
import LiquidGlass

Window {
    id: win
    width: 1440; height: 900
    minimumWidth: 1050; minimumHeight: 710
    visible: true
    color: "#0b0b10"
    title: "TikTok Factory · Glass Lab"
    property bool motionEnabled: true
    property bool glassEnabled: true
    property real phase: 0
    property int activeTab: 0
    property bool playing: false
    property real playhead: 0.32
    property bool autoExport: true
    property int count1: 3
    property int count2: 2
    property string notice: ""
    property var palette: ({fg:"#f3f1f8", muted:"#a7a4b4", soft:"#d3c4f1", accent:"#a98bdf"})
    // The animation is deliberately slow, and can be disabled or paused while minimized.
    NumberAnimation on phase {
        from: 0; to: 6.283185307; duration: 36000
        loops: Animation.Infinite; running: win.motionEnabled && win.visible && win.visibility !== Window.Minimized
    }

    Item {
        id: ambience
        anchors.fill: parent
        Rectangle { anchors.fill: parent; color: "#0b0b10" }
        // Radial gradients are drawn as scene-graph shapes, not a series of opaque cards.
        Shape {
            anchors.fill: parent
            ShapePath {
                strokeWidth: 0; strokeColor: "transparent"
                fillGradient: RadialGradient {
                    centerX: ambience.width*(0.72+0.12*Math.sin(win.phase))
                    centerY: ambience.height*(0.70+0.13*Math.cos(win.phase))
                    centerRadius: ambience.width*0.55
                    focalX: centerX; focalY: centerY
                    GradientStop { position: 0.0; color: "#4b255e" }
                    GradientStop { position: 0.36; color: "#291937" }
                    GradientStop { position: 0.72; color: "#15111f" }
                    GradientStop { position: 1.0; color: "#0b0b10" }
                }
                startX: 0; startY: 0
                PathLine { x: ambience.width; y: 0 }
                PathLine { x: ambience.width; y: ambience.height }
                PathLine { x: 0; y: ambience.height }
                PathLine { x: 0; y: 0 }
            }
        }
        Shape {
            anchors.fill: parent
            ShapePath {
                strokeWidth: 0; strokeColor: "transparent"
                fillGradient: RadialGradient {
                    centerX: ambience.width*(0.12+0.08*Math.cos(win.phase))
                    centerY: ambience.height*(0.10+0.06*Math.sin(win.phase))
                    centerRadius: ambience.width*0.34
                    focalX: centerX; focalY: centerY
                    GradientStop { position: 0; color: "#36446468" }
                    GradientStop { position: 1; color: "#00446468" }
                }
                startX: 0; startY: 0
                PathLine { x: ambience.width; y: 0 }
                PathLine { x: ambience.width; y: ambience.height }
                PathLine { x: 0; y: ambience.height }
                PathLine { x: 0; y: 0 }
            }
        }
    }

    component Copy: Text {
        color: win.palette.fg; font.family: uiFont
        font.pixelSize: 16; renderType: Text.QtRendering
        elide: Text.ElideRight
    }
    component QuietButton: AbstractButton {
        id: control
        property bool prominent: false
        property bool selected: false
        implicitWidth: Math.max(40, caption.implicitWidth+32)
        implicitHeight: 43
        hoverEnabled: true
        scale: down ? 0.96 : 1
        Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
        background: Rectangle {
            radius: 13
            color: control.prominent ? (control.hovered ? "#ad8be7" : "#8e70c1") :
                   control.selected ? "#375d477a" : control.hovered ? "#22ffffff" : "#0affffff"
            border.width: control.prominent || control.selected || control.activeFocus ? 1 : 0
            border.color: "#75d9c6f4"
            Behavior on color { ColorAnimation { duration: 230; easing.type: Easing.OutCubic } }
        }
        contentItem: Copy {
            id: caption; text: control.text
            color: control.enabled ? win.palette.fg : win.palette.muted
            font.pixelSize: 14; font.weight: Font.DemiBold
            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
        }
    }
    component GlassPanel: Item {
        id: panel
        property real corner: 24
        property alias shaderStatus: optical.shaderStatus
        property alias shaderLog: optical.shaderLog
        property real strength: 35
        property bool hoverable: false
        property real lightX: hoverable && hover.hovered ? hover.point.position.x/Math.max(1,width)-0.5 : -0.2
        Behavior on lightX { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
        default property alias body: content.data
        GlassSurface {
            id: optical
            anchors.fill: parent
            visible: win.glassEnabled
            backdrop: ambience
            backdropColor: win.color
            radius: panel.corner
            dark: true
            tintAmount: panel.strength
            light: Qt.point(panel.lightX,-0.96)
        }
        HoverHandler { id: hover; enabled: panel.hoverable }
        Item { id: content; anchors.fill: parent }
    }

    GlassPanel {
        id: sidebar
        objectName: "navGlass"
        x: 18; y: 18; width: 224; height: win.height-36
        corner: 27; strength: 27
        ColumnLayout {
            anchors.fill: parent; anchors.margins: 16; spacing: 7
            RowLayout {
                Layout.fillWidth: true; Layout.bottomMargin: 30; spacing: 11
                Rectangle {
                    width: 37; height: 37; radius: 12; color: "#8e70c1"; border.color: "#c5a5f8"
                    Copy { anchors.centerIn: parent; text: "F"; font.pixelSize: 23; font.weight: Font.Black }
                }
                Copy { text: "TikTok Factory"; font.pixelSize: 19; font.weight: Font.DemiBold }
            }
            Repeater {
                model: ["Монтаж","Медиатека","Песни","Субтитры","Эталоны","Проекты","Отгрузка","Обработка","Настройки"]
                delegate: AbstractButton {
                    id: nav
                    required property int index
                    required property string modelData
                    Layout.fillWidth: true; implicitHeight: 43
                    hoverEnabled: true
                    onClicked: {
                        if (index===0 || index===8) win.activeTab=index
                        else win.notice="В этой лаборатории проверяем главный экран. Остальные разделы не подключены."
                    }
                    background: Rectangle {
                        radius: 12; color: win.activeTab===nav.index ? "#405d477a" : nav.hovered ? "#16ffffff" : "transparent"
                        border.color: win.activeTab===nav.index ? "#46c7a6ec" : "transparent"
                        Behavior on color { ColorAnimation { duration: 230 } }
                    }
                    contentItem: RowLayout {
                        spacing: 12
                        Copy { text: ["▣","▧","♫","≡","◇","▤","↗","◷","⚙"][nav.index]; font.pixelSize: 17; color: win.activeTab===nav.index ? "#e4d2ff" : win.palette.muted }
                        Copy { text: nav.modelData; Layout.fillWidth: true; font.pixelSize: 15; color: win.activeTab===nav.index ? win.palette.fg : win.palette.muted }
                    }
                }
            }
            Item { Layout.fillHeight: true }
            Copy { text: "Glass Lab"; color: win.palette.soft; font.pixelSize: 13 }
            Copy { text: "Эксперимент · без доступа к данным"; color: win.palette.muted; font.pixelSize: 11; Layout.fillWidth: true }
        }
    }

    Item {
        id: workspace
        x: sidebar.x+sidebar.width+32; y: 24
        width: win.width-x-34; height: win.height-y-24
        ColumnLayout {
            anchors.fill: parent; spacing: 22
            RowLayout {
                Layout.fillWidth: true
                Copy { text: win.activeTab===8 ? "Настройки стекла" : "Монтаж"; font.pixelSize: 15; color: win.palette.muted }
                Item { Layout.fillWidth: true }
                Rectangle { width: 7; height: 7; radius: 4; color: "#87c9ae" }
                Copy { text: "Готов к работе"; font.pixelSize: 13; color: win.palette.muted }
                QuietButton { text: win.motionEnabled ? "Ⅱ" : "▶"; onClicked: win.motionEnabled=!win.motionEnabled; ToolTip.visible: hovered; ToolTip.text: "Анимация фона" }
            }
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                ColumnLayout {
                    anchors.fill: parent; spacing: 19
                    opacity: win.activeTab===0 ? 1 : 0
                    visible: opacity>0.005
                    enabled: win.activeTab===0
                    Behavior on opacity { NumberAnimation { duration: 300; easing.type: Easing.InOutCubic } }
                    RowLayout {
                        Layout.fillWidth: true
                        ColumnLayout {
                            spacing: 5
                            Copy { text: "Привет, Данил"; font.pixelSize: 15; color: win.palette.muted }
                            Copy { text: "Что сегодня монтируем?"; font.pixelSize: 38; font.weight: Font.DemiBold }
                        }
                        Item { Layout.fillWidth: true }
                        Copy { text: "▧  216     ♫  50     ▤  161"; font.pixelSize: 15; color: win.palette.soft }
                    }
                    GlassPanel {
                        objectName: "playerGlass"
                        Layout.fillWidth: true; Layout.preferredHeight: 98
                        corner: 23; strength: 31; hoverable: true
                        RowLayout {
                            anchors.fill: parent; anchors.margins: 18; spacing: 18
                            QuietButton {
                                id: play
                                text: win.playing ? "Ⅱ" : "▶"; prominent: true
                                Layout.preferredWidth: 54; Layout.preferredHeight: 54
                                onClicked: win.playing=!win.playing
                            }
                            ColumnLayout {
                                spacing: 5; Layout.preferredWidth: 188
                                Copy { text: "voidlove — Юбочка"; font.pixelSize: 19; font.weight: Font.DemiBold }
                                Copy { text: "00:"+String(Math.floor(win.playhead*20)).padStart(2,"0")+" / 00:20"; font.pixelSize: 13; color: win.palette.muted }
                            }
                            Item {
                                id: waveform
                                Layout.fillWidth: true; Layout.preferredHeight: 48
                                Row {
                                    anchors.fill: parent; spacing: 2
                                    Repeater {
                                        model: 78
                                        Rectangle {
                                            required property int index
                                            width: Math.max(1,(waveform.width-2*77)/78)
                                            height: 8+Math.abs(Math.sin(index*1.17)*Math.cos(index*0.24))*35
                                            y: (waveform.height-height)/2; radius: 2
                                            color: index/78 <= win.playhead ? "#d7b6ff" : "#80748e"
                                        }
                                    }
                                }
                                TapHandler { onTapped: win.playhead=Math.max(0,Math.min(1,point.position.x/waveform.width)) }
                            }
                            QuietButton { text: "Из библиотеки"; onClicked: win.notice="Выбор аудио не подключён в лаборатории." }
                            QuietButton { text: "+"; onClicked: win.notice="Это демонстрационный проигрыватель." }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Copy { text: "Аккаунты"; font.pixelSize: 22; font.weight: Font.DemiBold }
                        Item { Layout.fillWidth: true }
                        QuietButton { text: "Управление"; onClicked: win.notice="В прототипе два демонстрационных аккаунта. Рабочие четыре аккаунта сохранены." }
                    }
                    RowLayout {
                        Layout.fillWidth: true; spacing: 13
                        Repeater {
                            model: ["Unison Muz","Green Music"]
                            delegate: GlassPanel {
                                required property int index
                                required property string modelData
                                Layout.fillWidth: true; Layout.preferredHeight: 92
                                corner: 20; hoverable: true; strength: 26
                                RowLayout {
                                    anchors.fill: parent; anchors.margins: 15; spacing: 12
                                    Rectangle {
                                        width: 44; height: 44; radius: 13
                                        color: index===0 ? "#7554b8" : "#258b71"; border.color: "#55ffffff"
                                        Copy { anchors.centerIn: parent; text: index===0?"U":"G"; font.pixelSize: 21; font.weight: Font.Bold }
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true; spacing: 5
                                        Copy { text: modelData; font.pixelSize: 18; font.weight: Font.DemiBold }
                                        Copy { text: index===0?"Свой стиль":"Green Phantom"; font.pixelSize: 13; color: win.palette.muted }
                                    }
                                    QuietButton { text: "−"; onClicked: { if(index===0)win.count1=Math.max(0,win.count1-1);else win.count2=Math.max(0,win.count2-1) } }
                                    Copy { text: index===0?win.count1:win.count2; font.pixelSize: 22; font.weight: Font.DemiBold }
                                    QuietButton { text: "+"; onClicked: { if(index===0)win.count1=Math.min(99,win.count1+1);else win.count2=Math.min(99,win.count2+1) } }
                                }
                            }
                        }
                    }
                    GlassPanel {
                        objectName: "actionGlass"
                        Layout.fillWidth: true; Layout.preferredHeight: 76
                        corner: 21; strength: 30
                        RowLayout {
                            anchors.fill: parent; anchors.margins: 13; spacing: 12
                            AbstractButton {
                                id: toggle; implicitWidth: 48; implicitHeight: 28
                                onClicked: win.autoExport=!win.autoExport
                                background: Rectangle {
                                    radius: 14; color: win.autoExport?"#9878d0":"#4a4654"
                                    Behavior on color { ColorAnimation { duration: 220 } }
                                    Rectangle { width:22;height:22;radius:11;y:3;x:win.autoExport?23:3;color:"#faf6ff";Behavior on x { NumberAnimation { duration:230;easing.type:Easing.OutCubic } } }
                                }
                            }
                            Copy { text: "Автоэкспорт"; font.pixelSize: 14 }
                            Item { Layout.fillWidth: true }
                            QuietButton { text: "Создать "+(win.count1+win.count2)+" проектов   →"; prominent:true; enabled:win.count1+win.count2>0; onClicked:win.notice="Рендер не запускается: это отдельный визуальный прототип." }
                        }
                    }
                    Copy { text:"Недавние проекты";font.pixelSize:22;font.weight:Font.DemiBold }
                    RowLayout {
                        Layout.fillWidth: true; spacing: 12
                        Repeater {
                            model: ["Ночной город","Тихий снег","Она не из тех"]
                            delegate: Item {
                                required property int index
                                required property string modelData
                                Layout.fillWidth: true; Layout.preferredHeight: 140
                                Rectangle {
                                    anchors.top:parent.top; width:parent.width;height:94;radius:14
                                    gradient: Gradient { GradientStop {position:0;color:["#333b4c","#43404c","#2d3940"][index]} GradientStop {position:1;color:"#14151c"} }
                                    Copy { anchors.centerIn:parent;text:"▧";font.pixelSize:32;color:"#878295" }
                                }
                                Copy { x:2;y:103;width:parent.width-4;text:modelData;font.pixelSize:15;font.weight:Font.DemiBold }
                                Copy { x:2;y:123;width:parent.width-4;text:["Unison Muz  ·  Сегодня","Green Music  ·  Вчера","Unison Muz  ·  Вчера"][index];font.pixelSize:12;color:win.palette.muted }
                            }
                        }
                    }
                    Item { Layout.fillHeight: true }
                }
                ColumnLayout {
                    anchors.fill: parent; spacing: 20
                    opacity: win.activeTab===8 ? 1 : 0
                    visible: opacity>0.005; enabled: win.activeTab===8
                    Behavior on opacity { NumberAnimation { duration: 300; easing.type: Easing.InOutCubic } }
                    Copy { text:"Настройки стекла";font.pixelSize:38;font.weight:Font.DemiBold }
                    Copy { text:"Сравни материал с фоном и оцени плавность.";color:win.palette.muted }
                    RowLayout {
                        QuietButton { text:win.glassEnabled?"Шейдер включён":"Шейдер выключен"; selected:win.glassEnabled;onClicked:win.glassEnabled=!win.glassEnabled }
                        QuietButton { text:win.motionEnabled?"Фон движется":"Фон на паузе";selected:win.motionEnabled;onClicked:win.motionEnabled=!win.motionEnabled }
                    }
                    Item { Layout.fillHeight:true }
                }
            }
        }
    }
    Timer { interval: 100; repeat:true; running:win.playing && win.visibility!==Window.Minimized; onTriggered:win.playhead=(win.playhead+0.005)%1 }
    Rectangle {
        anchors.horizontalCenter:parent.horizontalCenter; anchors.bottom:parent.bottom; anchors.bottomMargin:20
        width:Math.min(win.width-60,toast.implicitWidth+40);height:48;radius:14;color:"#e82b2537";border.color:"#7bac90db"
        opacity:win.notice!==""?1:0;visible:opacity>0.005
        Behavior on opacity { NumberAnimation { duration:220 } }
        Copy { id:toast;anchors.centerIn:parent;text:win.notice;font.pixelSize:14 }
    }
    onNoticeChanged: if(notice!=="") noticeTimer.restart()
    Timer { id:noticeTimer;interval:3500;onTriggered:win.notice="" }
}
