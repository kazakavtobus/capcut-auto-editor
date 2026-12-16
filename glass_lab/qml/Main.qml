import QtQuick
import QtQuick.Window
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes
import LiquidGlass

Window {
    id: win
    width: 1440; height: 900
    minimumWidth: 1050; minimumHeight: 790
    visible: true
    color: "#0b0b10"
    title: "TikTok Factory · Glass Lab 5"
    property bool motionEnabled: true
    property bool glassEnabled: true
    readonly property bool ambientReady: violet.status === Image.Ready
    readonly property int ambientStatusCode: Number(violet.status)
    property real phase: 0
    readonly property int ambientCycleMs: 30000
    readonly property bool brandReady: brandImage.status === Image.Ready
    readonly property bool navInsetOk: navMarker.width <= navMenu.width && navMarker.x >= 0 && navMarker.x + navMarker.width <= navMenu.width
    function projectLabel(n) {
        const last = n % 10, tens = n % 100
        return n + (tens >= 11 && tens <= 14 ? " проектов" : last === 1 ? " проект" : last >= 2 && last <= 4 ? " проекта" : " проектов")
    }
    property real pointerX: 0
    property real pointerY: 0
    property var sections: ["Монтаж","Медиатека","Песни","Субтитры","Эталоны","Проекты","Отгрузка","Обработка","Настройки"]
    Behavior on pointerX { NumberAnimation { duration: 650; easing.type: Easing.OutCubic } }
    Behavior on pointerY { NumberAnimation { duration: 650; easing.type: Easing.OutCubic } }
    property int activeTab: 0
    property bool playing: false
    property real playhead: 0.32
    property bool autoExport: true
    property int count1: 3
    property int count2: 2
    property string notice: ""
    property var ink: ({fg:"#f3f1f8", muted:"#a7a4b4", soft:"#d3c4f1", accent:"#a98bdf"})
    // The animation is deliberately slow, and can be disabled or paused while minimized.
    NumberAnimation on phase {
        from: 0; to: 6.283185307; duration: win.ambientCycleMs
        loops: Animation.Infinite; running: win.motionEnabled && win.visible && win.visibility !== Window.Minimized
    }

    Item {
        id: ambience
        anchors.fill: parent
        clip: true
        Rectangle { anchors.fill: parent; color: "#09090e" }
        // A cached luminous texture, translated on the scene graph. No per-frame
        // geometry rebuild or CPU blur. Alpha preserves the black graphite base.
        Image {
            id: violet
            objectName: "violetGlow"
            source: "art/ambient.svg"
            width: ambience.width*1.08; height: ambience.height*1.32
            sourceSize: Qt.size(900,900)
            x: ambience.width*(0.03+0.32*Math.sin(win.phase))+win.pointerX*35
            y: ambience.height*(-0.18+0.25*Math.cos(win.phase))+win.pointerY*25
            opacity: 0.87+0.12*Math.sin(win.phase+0.7)
            scale: 1.0+0.10*Math.cos(win.phase)
            smooth: true
        }
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: "#10000000" }
                GradientStop { position: 1; color: "#59000000" }
            }
        }
        HoverHandler {
            onPointChanged: {
                if (win.motionEnabled) {
                    win.pointerX = point.position.x / Math.max(1, ambience.width) - 0.5
                    win.pointerY = point.position.y / Math.max(1, ambience.height) - 0.5
                }
            }
        }
    }

    component Glyph: Item {
        id: glyphBox
        property string glyph: "montage"
        implicitWidth: 20; implicitHeight: 20
        Image {
            anchors.fill: parent
            source: "icons/"+glyphBox.glyph+".svg"
            sourceSize: Qt.size(48,48)
            fillMode: Image.PreserveAspectFit
        }
    }

    component Copy: Text {
        color: win.ink.fg; font.family: uiFont
        font.pixelSize: 16; renderType: Text.QtRendering
        elide: Text.ElideRight
    }
    component GlassTip: ToolTip {
        id: tip
        delay: 500; timeout: 3500
        padding: 9
        y: -height-8
        x: parent ? (parent.width-width)/2 : 0
        background: Rectangle {
            radius: 11; color: "#ed24212d"; border.color: "#50aa94cc"
        }
        contentItem: Copy {
            text: tip.text; font.pixelSize: 13; font.weight: Font.Medium
            color: "#eee8f5"
        }
        enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 180; easing.type: Easing.OutCubic } }
        exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 120 } }
    }

    component QuietButton: AbstractButton {
        id: control
        property bool prominent: false
        property bool selected: false
        property int quantity: -1
        property real fixedWidth: 0
        implicitWidth: fixedWidth>0 ? fixedWidth : Math.max(40, caption.implicitWidth+32)
        implicitHeight: 43
        padding: 0
        hoverEnabled: true
        scale: down ? 0.975 : hovered ? (prominent ? 1.012 : 1.025) : 1
        Behavior on scale { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
        transform: Translate { y: control.hovered && !control.down ? -1 : 0; Behavior on y { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } } }
        background: Rectangle {
            radius: 14
            color: control.selected ? "#375d477a" : control.hovered ? "#18ffffff" : "#09ffffff"
            border.width: control.prominent || control.selected || control.activeFocus ? 1 : 0
            border.color: control.prominent ? (control.hovered ? "#91bda4e2" : "#52b7a3d8") : "#55d9c6f4"
            Behavior on color { ColorAnimation { duration: 230; easing.type: Easing.OutCubic } }
            Behavior on border.color { ColorAnimation { duration: 230 } }
            Rectangle {
                anchors.fill: parent; anchors.margins: 1
                radius: 13; visible: control.prominent
                opacity: control.enabled ? 1 : 0.42
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: control.hovered ? "#7653c0" : "#6542ab"; Behavior on color { ColorAnimation { duration: 260 } } }
                    GradientStop { position: 0.55; color: control.hovered ? "#9469db" : "#8458ca"; Behavior on color { ColorAnimation { duration: 260 } } }
                    GradientStop { position: 1; color: control.hovered ? "#b18ce9" : "#a479da"; Behavior on color { ColorAnimation { duration: 260 } } }
                }
            }
        }
        contentItem: Item {
            Copy {
                id: caption; text: control.text
                anchors.fill: parent
                visible: control.quantity < 0
                color: control.enabled ? win.ink.fg : win.ink.muted
                font.pixelSize: 14; font.weight: Font.DemiBold
                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
            }
            Item {
                visible: control.quantity >= 0
                anchors.fill: parent
                Copy {
                    objectName: "createCaption"
                    x: 18; width: parent.width-18-90; height: parent.height
                    text: "Создать проекты"; font.pixelSize: 15; font.weight: Font.DemiBold
                    verticalAlignment: Text.AlignVCenter
                    color: control.enabled ? "#ffffff" : win.ink.muted
                }
                Rectangle {
                    anchors.right: parent.right; anchors.rightMargin: 44
                    anchors.verticalCenter: parent.verticalCenter
                    width: 40; height: 28; radius: 9; color: "#24ffffff"
                    Copy {
                        objectName: "createCount"
                        anchors.centerIn: parent; width: 30; height: 28
                        text: String(Math.max(0,control.quantity)); font.pixelSize: 15; font.weight: Font.DemiBold
                        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                        color: "#ffffff"
                    }
                }
                Glyph { glyph: "arrow"; anchors.right: parent.right; anchors.rightMargin: 17; anchors.verticalCenter: parent.verticalCenter; width: 18; height: 18 }
            }
        }
    }

    component GlassPanel: Item {
        id: panel
        property real corner: 24
        property alias shaderStatus: optical.shaderStatus
        property alias shaderLog: optical.shaderLog
        property real strength: 35
        property bool hoverable: false
        property bool opticalEnabled: true
        property real lightX: hoverable && hover.hovered ? hover.point.position.x/Math.max(1,width)-0.5 : -0.2
        Behavior on lightX { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
        default property alias body: content.data
        GlassSurface {
            id: optical
            anchors.fill: parent
            visible: win.glassEnabled && panel.opticalEnabled
            backdrop: ambience
            backdropColor: win.color
            radius: panel.corner
            dark: true
            tintAmount: panel.strength
            light: Qt.point(panel.lightX,-0.96)
        }
        Rectangle {
            anchors.fill: parent; radius: panel.corner
            visible: !panel.opticalEnabled || !win.glassEnabled
            color: panel.hoverable && hover.hovered ? "#20ffffff" : "#0cffffff"
            border.color: panel.hoverable && hover.hovered ? "#77d5b9ff" : "#28ffffff"
            Behavior on color { ColorAnimation { duration: 260 } }
            Behavior on border.color { ColorAnimation { duration: 260 } }
        }
        HoverHandler { id: hover; enabled: panel.hoverable }
        Item { id: content; anchors.fill: parent }
    }

    GlassPanel {
        id: sidebar
        objectName: "navGlass"
        x: 18; y: 26; width: 210; height: win.height-52
        corner: 29; strength: 16
        ColumnLayout {
            anchors.fill: parent; anchors.margins: 16; spacing: 7
            RowLayout {
                Layout.fillWidth: true; Layout.bottomMargin: 30; spacing: 11
                Image {
                    id: brandImage
                    source: "art/factory.svg"
                    Layout.preferredWidth: 42; Layout.preferredHeight: 42
                    sourceSize: Qt.size(128,128)
                    fillMode: Image.PreserveAspectFit
                }
                Copy { text: "TikTok Factory"; Layout.fillWidth: true; font.pixelSize: 18; font.weight: Font.DemiBold }
            }
            Item {
                id: navMenu
                Layout.fillWidth: true
                Layout.preferredHeight: 9*48
                Rectangle {
                    id: navMarker
                    objectName: "navMarker"
                    x: 0; y: win.activeTab*48
                    width: parent.width; height: 43; radius: 13
                    border.color: "#32cbb4ed"
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: "#12d8cde9" }
                        GradientStop { position: 0.40; color: "#245e477e" }
                        GradientStop { position: 0.76; color: "#536c4599" }
                        GradientStop { position: 1; color: "#98794bb1" }
                    }
                    Behavior on y { NumberAnimation { duration: 350; easing.type: Easing.OutCubic } }
                }
                Repeater {
                    model: win.sections
                    delegate: AbstractButton {
                        id: nav
                        required property int index
                        required property string modelData
                        x: 0; y: index*48; width: parent.width; height: 43
                        leftPadding: 12; rightPadding: 15; topPadding: 0; bottomPadding: 0
                        hoverEnabled: true
                        onClicked: win.activeTab=index
                        background: Rectangle {
                            radius: 13; color: nav.hovered && win.activeTab!==nav.index ? "#18ffffff" : "transparent"
                            Behavior on color { ColorAnimation { duration: 230 } }
                        }
                        contentItem: RowLayout {
                            spacing: 11
                            Glyph { glyph: ["montage","media","songs","captions","profiles","projects","send","tasks","settings"][nav.index]; opacity: win.activeTab===nav.index ? 1 : 0.72 }
                            Copy { text: nav.modelData; Layout.fillWidth: true; font.pixelSize: 15; font.weight: win.activeTab===nav.index ? Font.DemiBold : Font.Medium; color: win.activeTab===nav.index ? win.ink.fg : "#b8b2c3"; Behavior on color { ColorAnimation { duration: 220 } } }
                        }
                    }
                }
            }
            Item { Layout.fillHeight: true }
            RowLayout {
                Layout.fillWidth: true; spacing: 7
                Rectangle { width: 6; height: 6; radius: 3; color: "#b69ae3" }
                Copy { text: "Glass Lab 5"; font.pixelSize: 13; font.weight: Font.Medium; color: win.ink.soft }
                Item { Layout.fillWidth: true }
            }
        }
    }

    Item {
        id: workspace
        x: sidebar.x+sidebar.width+32; y: 24
        width: win.width-x-34; height: win.height-y-26
        ColumnLayout {
            anchors.fill: parent; spacing: 22
            RowLayout {
                Layout.fillWidth: true
                Copy { text: win.sections[win.activeTab]; font.pixelSize: 15; color: win.ink.muted }
                Item { Layout.fillWidth: true }
                Rectangle { width: 7; height: 7; radius: 4; color: "#87c9ae" }
                Copy { text: "Демо-режим"; font.pixelSize: 13; color: win.ink.muted }
                QuietButton { text: win.motionEnabled ? "Ⅱ" : "▶"; onClicked: win.motionEnabled=!win.motionEnabled; GlassTip { visible: parent.hovered; text: "Анимация фона" } }
            }
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                ColumnLayout {
                    objectName: "montagePage"
                    anchors.fill: parent; spacing: 14
                    transform: Translate { y: win.activeTab===0 ? 0 : 24; Behavior on y { NumberAnimation { duration: 340; easing.type: Easing.OutCubic } } }
                    opacity: win.activeTab===0 ? 1 : 0
                    visible: opacity>0.005
                    enabled: win.activeTab===0
                    Behavior on opacity { NumberAnimation { duration: 300; easing.type: Easing.InOutCubic } }
                    RowLayout {
                        Layout.fillWidth: true
                        ColumnLayout {
                            spacing: 5
                            Copy { text: "Привет, Данил"; font.pixelSize: 15; color: win.ink.muted }
                            Copy { text: "Что сегодня монтируем?"; font.pixelSize: workspace.width<930 ? 30 : 38; font.weight: Font.DemiBold }
                        }
                        Item { Layout.fillWidth: true }
                        GlassPanel {
                            objectName: "statsGlass"
                            Layout.preferredWidth: 250; Layout.preferredHeight: 48
                            Layout.alignment: Qt.AlignVCenter
                            corner: 17; strength: 12; opticalEnabled: false
                            RowLayout {
                                anchors.fill: parent; anchors.leftMargin: 13; anchors.rightMargin: 13
                                spacing: 8
                                Repeater {
                                    model: [
                                        {glyph:"media", value:"216", title:"Медиатека", tab:1},
                                        {glyph:"songs", value:"50", title:"Песни", tab:2},
                                        {glyph:"projects", value:"161", title:"Проекты", tab:5}
                                    ]
                                    delegate: AbstractButton {
                                        id: stat
                                        required property var modelData
                                        Layout.fillWidth: true; Layout.preferredHeight: 36
                                        hoverEnabled: true
                                        onClicked: win.activeTab=modelData.tab
                                        GlassTip { visible: stat.hovered; text: stat.modelData.title }
                                        background: Rectangle {
                                            radius: 10; color: stat.hovered ? "#21ffffff" : "transparent"
                                            Behavior on color { ColorAnimation { duration: 200 } }
                                        }
                                        contentItem: RowLayout {
                                            spacing: 6
                                            Glyph { glyph: stat.modelData.glyph; opacity: stat.hovered ? 1 : 0.78 }
                                            Copy { text: stat.modelData.value; font.pixelSize: 15; font.weight: Font.DemiBold; Layout.fillWidth: true }
                                        }
                                    }
                                }
                            }
                        }
                    }
                    GlassPanel {
                        objectName: "playerGlass"
                        Layout.fillWidth: true; Layout.preferredHeight: 98
                        corner: 26; strength: 15; hoverable: true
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
                                Copy { text: "00:"+String(Math.floor(win.playhead*20)).padStart(2,"0")+" / 00:20"; font.pixelSize: 13; color: win.ink.muted }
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
                    Item {
                        id: accountRow
                        Layout.fillWidth: true; Layout.preferredHeight: 92
                        Repeater {
                            model: ["Unison Muz","Green Music"]
                            delegate: GlassPanel {
                                id: accountCard
                                required property int index
                                required property string modelData
                                x: index * (width + 13)
                                width: (accountRow.width-13)/2
                                height: accountRow.height
                                corner: 22; hoverable: true; strength: 26; opticalEnabled: false
                                Rectangle {
                                    id: accountAvatar
                                    x: 15; anchors.verticalCenter: parent.verticalCenter
                                    width: 44; height: 44; radius: 13
                                    color: accountCard.index===0 ? "#7554b8" : "#258b71"; border.color: "#55ffffff"
                                    Copy { anchors.centerIn: parent; text: accountCard.index===0?"U":"G"; font.pixelSize: 21; font.weight: Font.Bold }
                                }
                                Column {
                                    anchors.left: accountAvatar.right; anchors.leftMargin: 12
                                    anchors.right: accountStepper.left; anchors.rightMargin: 10
                                    anchors.verticalCenter: parent.verticalCenter; spacing: 5
                                    Copy { width: parent.width; text: accountCard.modelData; font.pixelSize: 18; font.weight: Font.DemiBold }
                                    Copy { width: parent.width; text: accountCard.index===0?"Свой стиль":"Green Phantom"; font.pixelSize: 13; color: win.ink.muted }
                                }
                                Item {
                                    id: accountStepper
                                    anchors.right: parent.right; anchors.rightMargin: 15
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: 142; height: 43
                                    QuietButton {
                                        x: 0; width: 42; height: 43; text: "−"; fixedWidth: 42
                                        onClicked: { if(accountCard.index===0)win.count1=Math.max(0,win.count1-1);else win.count2=Math.max(0,win.count2-1) }
                                    }
                                    Copy {
                                        objectName: "accountCount"+accountCard.index
                                        x: 52; width: 38; height: 43
                                        text: accountCard.index===0?win.count1:win.count2
                                        font.pixelSize: 22; font.weight: Font.DemiBold
                                        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                                    }
                                    QuietButton {
                                        x: 100; width: 42; height: 43; text: "+"; fixedWidth: 42
                                        onClicked: { if(accountCard.index===0)win.count1=Math.min(99,win.count1+1);else win.count2=Math.min(99,win.count2+1) }
                                    }
                                }
                            }
                        }
                    }
                    GlassPanel {
                        objectName: "actionGlass"
                        Layout.fillWidth: true; Layout.preferredHeight: 76
                        corner: 24; strength: 18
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
                            QuietButton { objectName: "createProjects"; text: "Создать "+win.projectLabel(win.count1+win.count2); quantity: win.count1+win.count2; fixedWidth: 258; prominent:true; Layout.preferredWidth: 258; Layout.minimumWidth: 258; Layout.maximumWidth: 258; Layout.preferredHeight: 50; enabled:win.count1+win.count2>0; onClicked:win.notice="Рендер не запускается: это отдельный визуальный прототип." }
                        }
                    }
                    Copy { text:"Недавние проекты";font.pixelSize:22;font.weight:Font.DemiBold }
                    RowLayout {
                        id: recentRow
                        objectName: "recentRow"
                        Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 145; spacing: 12
                        Repeater {
                            model: ["Ночной город","Тихий снег","Она не из тех"]
                            delegate: Item {
                                required property int index
                                required property string modelData
                                Layout.fillWidth: true; Layout.fillHeight: true
                                Rectangle {
                                    id: recentArt
                                    anchors.top:parent.top; width:parent.width;height:Math.max(85,parent.height-50);radius:17
                                    border.color: "#25e2d5ff"; clip: true
                                    Image {
                                        anchors.fill: parent; anchors.margins: 1
                                        source: "art/preview"+index+".svg"; fillMode: Image.PreserveAspectCrop
                                    }
                                    Rectangle { anchors.bottom:parent.bottom; anchors.right:parent.right; anchors.margins:10; width:42;height:30;radius:9;color:"#a5181422"; Glyph { anchors.centerIn:parent;glyph:"play" } }
                                    HoverHandler { id:recentHover }
                                    Rectangle { anchors.fill:parent;radius:17;color:"#20ffffff";opacity:recentHover.hovered?1:0;Behavior on opacity { NumberAnimation { duration:220 } } }
                                    TapHandler { onTapped: win.activeTab=5 }
                                }
                                Copy { x:2;y:recentArt.height+8;width:parent.width-4;text:modelData;font.pixelSize:15;font.weight:Font.DemiBold }
                                RowLayout {
                                    x:2; y:recentArt.height+30; width:parent.width-4; spacing: 6
                                    Rectangle { width: 7; height: 7; radius: 4; color: index===1 ? "#6ec6a6" : "#bfa2ee" }
                                    Copy { text: index===1 ? "Green Music" : "Unison Muz"; font.pixelSize:13; font.weight:Font.Medium; color:win.ink.soft; Layout.fillWidth:true }
                                    Copy { text:index===0?"Сегодня":"Вчера";font.pixelSize:12;color:win.ink.muted }
                                }
                            }
                        }
                    }
                }
                ColumnLayout {
                    anchors.fill: parent; spacing: 18
                    opacity: win.activeTab>0 && win.activeTab<8 ? 1 : 0
                    visible: opacity>0.005; enabled: win.activeTab>0 && win.activeTab<8
                    Behavior on opacity { NumberAnimation { duration: 320; easing.type: Easing.InOutCubic } }
                    transform: Translate { y: opacity>0.99 ? 0 : 20; Behavior on y { NumberAnimation { duration: 320; easing.type: Easing.OutCubic } } }
                    Copy { text: win.sections[win.activeTab]; font.pixelSize: 38; font.weight: Font.DemiBold }
                    Copy { text: "Экран в разработке · демонстрационные данные"; color: win.ink.muted }
                    GlassPanel {
                        Layout.fillWidth: true; Layout.preferredHeight: 115; strength: 14
                        RowLayout {
                            anchors.fill: parent; anchors.margins: 24; spacing: 18
                            Glyph { glyph: ["montage","media","songs","captions","profiles","projects","send","tasks","settings"][win.activeTab]; width: 34; height: 34 }
                            Copy { text: "Рабочие данные не подключены"; font.pixelSize: 21; font.weight: Font.DemiBold }
                            Item { Layout.fillWidth: true }
                            QuietButton { text: "К монтажу"; onClicked: win.activeTab=0 }
                        }
                    }
                    Item { Layout.fillHeight: true }
                }
                ColumnLayout {
                    objectName: "settingsPage"
                    anchors.fill: parent; spacing: 20
                    transform: Translate { y: win.activeTab===8 ? 0 : 24; Behavior on y { NumberAnimation { duration: 340; easing.type: Easing.OutCubic } } }
                    opacity: win.activeTab===8 ? 1 : 0
                    visible: opacity>0.005; enabled: win.activeTab===8
                    Behavior on opacity { NumberAnimation { duration: 300; easing.type: Easing.InOutCubic } }
                    Copy { text:"Настройки стекла";font.pixelSize:38;font.weight:Font.DemiBold }
                    Copy { text:"Сравни материал с фоном и оцени плавность.";color:win.ink.muted }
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
