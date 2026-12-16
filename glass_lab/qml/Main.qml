import QtQuick
import QtQuick.Window
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes
import QtQuick.Effects
import LiquidGlass

Window {
    id: win
    width: 1440; height: 900
    minimumWidth: 1050; minimumHeight: 790
    visible: true
    color: "#0b0b10"
    flags: Qt.Window | Qt.FramelessWindowHint
    title: "TikTok Factory · Glass Lab 6"
    property bool motionEnabled: true
    property bool maximized: visibility === Window.Maximized
    function toggleMaximize() { if (maximized) showNormal(); else showMaximized() }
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
                    GradientStop { position: 0; color: control.hovered ? "#8f57f3" : "#7944dd"; Behavior on color { ColorAnimation { duration: 260 } } }
                    GradientStop { position: 0.55; color: control.hovered ? "#a46af5" : "#9555e8"; Behavior on color { ColorAnimation { duration: 260 } } }
                    GradientStop { position: 1; color: control.hovered ? "#bd88f4" : "#ac6deb"; Behavior on color { ColorAnimation { duration: 260 } } }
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


    component WorkspacePage: Item {
        id: page
        property int tab: -1
        default property alias body: bodyColumn.data
        anchors.fill: parent
        opacity: win.activeTab===tab?1:0
        visible: opacity>0.005
        enabled: win.activeTab===tab
        Behavior on opacity { NumberAnimation { duration: 280; easing.type: Easing.InOutCubic } }
        transform: Translate { y: win.activeTab===page.tab?0:18; Behavior on y { NumberAnimation { duration: 320; easing.type: Easing.OutCubic } } }
        ColumnLayout { id:bodyColumn; anchors.fill:parent; spacing:14 }
    }
    component Heading: RowLayout {
        id: headingRow
        property string title: ""
        property string detail: ""
        property string actionText: ""
        signal action()
        Layout.fillWidth:true
        ColumnLayout {
            Layout.fillWidth:true; spacing:5
            Copy { text:headingRow.title; font.pixelSize:34; font.weight:Font.DemiBold; Layout.fillWidth:true }
            Copy { text:headingRow.detail; color:win.ink.muted; font.pixelSize:14; Layout.fillWidth:true }
        }
        QuietButton { text:headingRow.actionText; visible:text!==""; prominent:true; onClicked:headingRow.action() }
    }
    component SearchBox: TextField {
        id: field
        implicitHeight:44
        placeholderText:"Поиск"
        font.family:uiFont; font.pixelSize:14
        color:win.ink.fg; placeholderTextColor:"#938b9e"; selectionColor:"#7655b5"
        leftPadding:16; rightPadding:16; topPadding:0; bottomPadding:0
        verticalAlignment: TextInput.AlignVCenter
        background:Rectangle { radius:13; color:"#12ffffff"; border.color:field.activeFocus?"#9e7ad9":"#29ffffff"; Behavior on border.color { ColorAnimation { duration:180 } } }
    }
    component FilterBar: RowLayout {
        id: filters
        property var options: ["Все"]
        property int current: 0
        spacing:7
        Repeater {
            model:filters.options
            delegate:QuietButton {
                required property int index
                required property string modelData
                text:modelData; selected:filters.current===index
                implicitHeight:37
                onClicked:filters.current=index
            }
        }
    }
    component SampleArt: Rectangle {
        id: picture
        property int sample: 0
        radius:15; color:"#17151f"
        Image { id:artSource; anchors.fill:parent; source:"art/preview"+(picture.sample%3)+".svg"; fillMode:Image.PreserveAspectCrop; visible:false }
        Rectangle { id:artMask; anchors.fill:parent;radius:picture.radius;color:"white";visible:false;layer.enabled:true }
        MultiEffect {
            anchors.fill:parent;source:artSource;autoPaddingEnabled:false
            maskEnabled:true;maskSource:artMask;maskThresholdMin:0.5;maskSpreadAtMin:1.0
        }
    }
    component DataRow: Rectangle {
        id: dataRow
        property string title:""
        property string detail:""
        property string status:""
        property string glyph:"projects"
        property bool picked:false
        property bool selectable:false
        signal activated()
        width:parent?parent.width:0
        implicitHeight:62; height:implicitHeight; radius:14
        color:picked?"#48634891":rowHover.hovered?"#18ffffff":"#09ffffff"
        border.color:picked?"#83b99ce7":"#15ffffff"
        Behavior on color { ColorAnimation { duration:190 } }
        HoverHandler { id:rowHover }
        TapHandler { onTapped:dataRow.activated() }
        RowLayout {
            anchors.fill:parent; anchors.leftMargin:14; anchors.rightMargin:14; spacing:12
            Rectangle {
                visible:dataRow.selectable
                width:23;height:23;radius:7
                color:dataRow.picked?"#9459e6":"#14ffffff";border.color:dataRow.picked?"#d4b8ff":"#58ffffff"
                Behavior on color { ColorAnimation { duration:180 } }
                Glyph { anchors.centerIn:parent;glyph:"check";width:16;height:16;opacity:dataRow.picked?1:0;Behavior on opacity { NumberAnimation { duration:150 } } }
            }
            Rectangle {
                width:36;height:36;radius:10;color:"#22b79ce3"
                Glyph { anchors.centerIn:parent;glyph:dataRow.glyph }
            }
            ColumnLayout {
                Layout.fillWidth:true;spacing:4
                Copy { text:dataRow.title;Layout.fillWidth:true;font.pixelSize:16;font.weight:Font.DemiBold }
                Copy { text:dataRow.detail;Layout.fillWidth:true;font.pixelSize:12;color:win.ink.muted }
            }
            Copy { text:dataRow.status; font.pixelSize:13; color:"#bca6e0" }
            Glyph { glyph:"arrow";opacity:0.65 }
        }
    }
    component CaptionField: TextField {
        id: input
        font.family:uiFont; font.pixelSize:15
        color:win.ink.fg; selectionColor:"#7854bc"; selectByMouse:true
        leftPadding:10;rightPadding:10;topPadding:0;bottomPadding:0
        verticalAlignment:TextInput.AlignVCenter
        background:Rectangle { radius:9; color:input.activeFocus?"#24ffffff":"#07ffffff";border.color:input.activeFocus?"#77b79be5":"#00ffffff";Behavior on color { ColorAnimation { duration:180 } } }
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
                Copy { text: "Glass Lab 6"; font.pixelSize: 13; font.weight: Font.Medium; color: win.ink.soft }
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
                Item {
                    Layout.fillWidth:true;Layout.preferredHeight:43
                    Copy { anchors.left:parent.left;anchors.verticalCenter:parent.verticalCenter;text:win.sections[win.activeTab];font.pixelSize:15;color:win.ink.muted }
                    TapHandler { onDoubleTapped:win.toggleMaximize() }
                    DragHandler { target:null;onActiveChanged:if(active)windowBridge.moveWindow() }
                }
                Rectangle { width: 7; height: 7; radius: 4; color: "#87c9ae" }
                Copy { text: "Демо-режим"; font.pixelSize: 13; color: win.ink.muted }
                QuietButton { text: win.motionEnabled ? "Ⅱ" : "▶"; onClicked: win.motionEnabled=!win.motionEnabled; GlassTip { visible: parent.hovered; text: "Анимация фона" } }
                Repeater {
                    model:["minimize",win.maximized?"restore":"maximize","close"]
                    delegate:AbstractButton {
                        id:chromeButton
                        required property int index;required property string modelData
                        objectName:"windowControl"+index
                        Layout.preferredWidth:36;Layout.preferredHeight:34
                        hoverEnabled:true
                        onClicked:{if(index===0)win.showMinimized();else if(index===1)win.toggleMaximize();else win.close()}
                        background:Rectangle { radius:10;color:chromeButton.hovered?(chromeButton.index===2?"#b43e55":"#25ffffff"):"transparent";Behavior on color { ColorAnimation { duration:170 } } }
                        contentItem:Item { Glyph { anchors.centerIn:parent;glyph:chromeButton.modelData;width:17;height:17 } }
                    }
                }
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
                                SampleArt {
                                    id: recentArt
                                    objectName:"recentArt"+index
                                    anchors.top:parent.top; width:parent.width;height:Math.max(85,parent.height-50);radius:17
                                    sample:index; border.color: "#25e2d5ff"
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

                WorkspacePage {
                    id:mediaPage; tab:1; objectName:"page1"
                    property int chosen:-1
                    property var clips:["Ночной город","Снежная улица","Вечерние огни","В движении","Туман","На рассвете","Тихий снег","Мокрый асфальт","Свет в окне"]
                    Heading { title:"Медиатека"; detail:"Фрагменты для новых роликов"; actionText:"＋ Добавить"; onAction:win.notice="Импорт файлов появится после подключения рабочей библиотеки." }
                    RowLayout {
                        Layout.fillWidth:true
                        SearchBox { id:mediaSearch; Layout.fillWidth:true; placeholderText:"Найти фрагмент" }
                        QuietButton { text:mediaOrder.current?"Сначала старые":"Сначала новые"; onClicked:mediaOrder.current=1-mediaOrder.current }
                    }
                    FilterBar { id:mediaOrder; visible:false; options:["Новые","Старые"] }
                    Flickable {
                        Layout.fillWidth:true; Layout.fillHeight:true; clip:true; contentHeight:mediaGrid.height
                        ScrollBar.vertical:ScrollBar {}
                        GridLayout {
                            id:mediaGrid; width:parent.width-8; columns:width>950?4:3; rowSpacing:12; columnSpacing:12
                            Repeater {
                                model:mediaOrder.current?mediaPage.clips.slice().reverse():mediaPage.clips
                                delegate:Item {
                                    required property int index
                                    required property string modelData
                                    visible: modelData.toLowerCase().indexOf(mediaSearch.text.toLowerCase())>=0
                                    Layout.fillWidth:true; Layout.preferredHeight:mediaGrid.columns===4?174:185
                                    SampleArt { id:thumb; width:parent.width; height:parent.height-43; sample:index }
                                    Rectangle { anchors.fill:thumb; radius:15; color:"transparent"; border.width:mediaPage.chosen===index?2:1; border.color:mediaPage.chosen===index?"#b998ee":"#29ffffff" }
                                    Rectangle { anchors.right:thumb.right;anchors.bottom:thumb.bottom;anchors.margins:8;width:49;height:25;radius:8;color:"#a015111d";Copy { anchors.centerIn:parent;text:"0:"+String(12+index);font.pixelSize:12 } }
                                    Copy { y:thumb.height+8; width:parent.width; text:modelData; font.pixelSize:15;font.weight:Font.DemiBold }
                                    Copy { y:thumb.height+28; text:"1080 × 1920"; color:win.ink.muted;font.pixelSize:12 }
                                    TapHandler { onTapped:mediaPage.chosen=index }
                                }
                            }
                        }
                    }
                }
                WorkspacePage {
                    id:songsPage; tab:2;objectName:"page2"
                    property int selectedSong:-1
                    property var tracks:[["voidlove — Юбочка","12 фраз · 4 проекта",true],["Борис КолBASSoFF — Она не из тех","18 фраз · 6 проектов",true],["Арчик — Чудит","8 фраз · 2 проекта",false],["Ночной Хулиган — Тайны","Нет текста",false],["Seewoow — По секрету на весь мир","21 фраза · 3 проекта",true],["Маджи — Хищная","Черновик",false]]
                    Heading { title:"Песни";detail:"Треки и сохранённые тексты"; actionText:"＋ Добавить";onAction:win.notice="Добавление песни — в будущей рабочей интеграции." }
                    RowLayout { Layout.fillWidth:true
                        SearchBox { id:songSearch;Layout.fillWidth:true;placeholderText:"Найти песню" }
                        FilterBar { id:songFilter;options:["Все","Проверено","Черновики"] }
                        QuietButton { text:"Сбросить";onClicked:{songFilter.current=0;songSearch.clear()} }
                    }
                    Flickable {
                        Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentHeight:songRows.height
                        ScrollBar.vertical:ScrollBar {}
                        Column {
                            id:songRows;width:parent.width-8;spacing:7
                            Repeater {
                                model:songsPage.tracks
                                delegate:DataRow {
                                    required property int index;required property var modelData
                                    visible:modelData[0].toLowerCase().indexOf(songSearch.text.toLowerCase())>=0 && (songFilter.current===0 || modelData[2]===(songFilter.current===1))
                                    title:modelData[0];detail:modelData[1];status:modelData[2]?"✓ Проверено":"Черновик";glyph:"songs";picked:songsPage.selectedSong===index
                                    onActivated:songsPage.selectedSong=index
                                }
                            }
                        }
                    }
                    RowLayout { Layout.fillWidth:true; Item { Layout.fillWidth:true }
                        QuietButton { text:"Редактировать текст";enabled:songsPage.selectedSong>=0;prominent:true;onClicked:win.activeTab=3 }
                    }
                }
                WorkspacePage {
                    id:captionPage;tab:3;objectName:"page3"
                    property int selectedPhrase:0
                    property real cursor:0.31
                    property bool previewPlaying:false
                    Heading { title:"Редактор субтитров";detail:"voidlove — Юбочка";actionText:"Сохранить";onAction:win.notice="Изменения сохранены в текущем демо-сеансе." }
                    ListModel {
                        id:phrases
                        ListElement { start:"00:00.0"; end:"00:02.4"; phrase:"Ночь за окном" }
                        ListElement { start:"00:02.4"; end:"00:05.2"; phrase:"И мы опять одни" }
                        ListElement { start:"00:05.2"; end:"00:08.6"; phrase:"Не отпускай меня" }
                        ListElement { start:"00:08.6"; end:"00:12.0"; phrase:"До самого утра" }
                        ListElement { start:"00:12.0"; end:"00:16.5"; phrase:"Только ты и я" }
                        ListElement { start:"00:16.5"; end:"00:20.0"; phrase:"Останься рядом" }
                    }
                    RowLayout {
                        Layout.fillWidth:true;Layout.fillHeight:true;spacing:16
                        ColumnLayout {
                            Layout.fillWidth:true;Layout.fillHeight:true;spacing:8
                            RowLayout { Layout.fillWidth:true
                                Copy { text:"Тайминг";font.pixelSize:14;color:win.ink.muted;Layout.preferredWidth:180 }
                                Copy { text:"Текст фразы";font.pixelSize:14;color:win.ink.muted;Layout.fillWidth:true }
                            }
                            Flickable {
                                Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentHeight:phraseRows.height
                                ScrollBar.vertical:ScrollBar {}
                                Column {
                                    id:phraseRows;width:parent.width-6;spacing:6
                                    Repeater {
                                        model:phrases
                                        delegate:Rectangle {
                                            id:phraseRow
                                            required property int index; required property string start;required property string end;required property string phrase
                                            width:parent.width;height:48;radius:12
                                            color:captionPage.selectedPhrase===index?"#3b7651ad":"#0cffffff"
                                            border.color:captionPage.selectedPhrase===index?"#77bda0eb":"#18ffffff"
                                            Behavior on color { ColorAnimation { duration:180 } }
                                            RowLayout {
                                                anchors.fill:parent;anchors.margins:5;spacing:5
                                                CaptionField { text:phraseRow.start;Layout.preferredWidth:85;Layout.fillHeight:true;onActiveFocusChanged:if(activeFocus)captionPage.selectedPhrase=phraseRow.index;onEditingFinished:phrases.setProperty(phraseRow.index,"start",text) }
                                                CaptionField { text:phraseRow.end;Layout.preferredWidth:85;Layout.fillHeight:true;onActiveFocusChanged:if(activeFocus)captionPage.selectedPhrase=phraseRow.index;onEditingFinished:phrases.setProperty(phraseRow.index,"end",text) }
                                                CaptionField { text:phraseRow.phrase;Layout.fillWidth:true;Layout.fillHeight:true;onActiveFocusChanged:if(activeFocus)captionPage.selectedPhrase=phraseRow.index;onEditingFinished:phrases.setProperty(phraseRow.index,"phrase",text) }
                                            }
                                        }
                                    }
                                }
                            }
                            RowLayout {
                                Layout.fillWidth:true
                                QuietButton { text:"＋ Фраза";onClicked:{phrases.append({start:"00:20.0",end:"00:22.0",phrase:"Новая фраза"});captionPage.selectedPhrase=phrases.count-1} }
                                QuietButton { text:"Удалить";enabled:phrases.count>0;onClicked:{phrases.remove(captionPage.selectedPhrase);captionPage.selectedPhrase=Math.max(0,Math.min(captionPage.selectedPhrase,phrases.count-1))} }
                                Item { Layout.fillWidth:true }
                            }
                        }
                        GlassPanel {
                            Layout.preferredWidth:workspace.width<900?192:230;Layout.fillHeight:true;corner:20;opticalEnabled:false
                            ColumnLayout {
                                anchors.fill:parent;anchors.margins:12;spacing:9
                                Copy { text:"Предпросмотр";font.pixelSize:15;font.weight:Font.DemiBold;Layout.fillWidth:true }
                                Item {
                                    id:portraitSlot
                                    Layout.fillWidth:true;Layout.fillHeight:true
                                    SampleArt {
                                        objectName:"portraitPreview"
                                        anchors.centerIn:parent
                                        width:Math.max(1,Math.min(parent.width,parent.height*9/16))
                                        height:width*16/9
                                        radius:13;sample:0
                                        Copy { anchors.centerIn:parent;width:parent.width-20;text:phrases.count?phrases.get(captionPage.selectedPhrase).phrase:"";font.pixelSize:Math.min(20,parent.width/9);font.weight:Font.Bold;wrapMode:Text.WordWrap;horizontalAlignment:Text.AlignHCenter;style:Text.Outline;styleColor:"#18121e" }
                                    }
                                }
                                QuietButton { text:captionPage.previewPlaying?"Ⅱ  Пауза":"▶  Смотреть";Layout.fillWidth:true;onClicked:captionPage.previewPlaying=!captionPage.previewPlaying }
                            }
                        }
                    }
                    GlassPanel {
                        Layout.fillWidth:true;Layout.preferredHeight:124;corner:18;opticalEnabled:false
                        ColumnLayout {
                            anchors.fill:parent;anchors.margins:12;spacing:7
                            RowLayout { Layout.fillWidth:true;Copy { text:"Таймлайн";font.pixelSize:14;font.weight:Font.DemiBold }
Item { Layout.fillWidth:true }
Copy { text:(captionPage.cursor*20).toFixed(1)+" / 20 с";font.pixelSize:13;color:win.ink.muted } }
                            Item {
                                id:timeline;Layout.fillWidth:true;Layout.fillHeight:true
                                Row {
                                    anchors.fill:parent;spacing:3
                                    Repeater {
                                        model:Math.max(1,phrases.count)
                                        delegate:Rectangle {
                                            required property int index
                                            width:Math.max(1,(timeline.width-3*(phrases.count-1))/Math.max(1,phrases.count));height:34;radius:7
                                            color:captionPage.selectedPhrase===index?"#966ccf":"#5f466e"
                                            Copy { anchors.centerIn:parent;width:parent.width-8;text:phrases.count?phrases.get(index).phrase:"";font.pixelSize:11;horizontalAlignment:Text.AlignHCenter }
                                            TapHandler { onTapped:{captionPage.selectedPhrase=index;captionPage.cursor=index/Math.max(1,phrases.count)} }
                                        }
                                    }
                                }
                                Rectangle { x:Math.min(timeline.width-2,timeline.width*captionPage.cursor);width:2;height:timeline.height;radius:1;color:"#e9d8ff";Behavior on x { NumberAnimation { duration:100 } } }
                                Slider {
                                    id: scrubber
                                    anchors.bottom:parent.bottom;width:parent.width;height:22;from:0;to:1;value:captionPage.cursor;onMoved:captionPage.cursor=value
                                    background:Rectangle {
                                        x:scrubber.leftPadding;y:scrubber.topPadding+(scrubber.availableHeight-height)/2
                                        width:scrubber.availableWidth;height:4;radius:2;color:"#35ffffff"
                                        Rectangle { width:parent.width*scrubber.visualPosition;height:parent.height;radius:2;color:"#aa78ef" }
                                    }
                                    handle:Rectangle {
                                        x:scrubber.leftPadding+scrubber.visualPosition*(scrubber.availableWidth-width);y:scrubber.topPadding+(scrubber.availableHeight-height)/2
                                        width:13;height:13;radius:7;color:scrubber.pressed?"#ffffff":"#c7a2ff";border.color:"#e1caff"
                                    }
                                }
                            }
                        }
                    }
                    Timer { interval:100;repeat:true;running:captionPage.previewPlaying&&win.activeTab===3;onTriggered:captionPage.cursor=(captionPage.cursor+0.005)%1 }
                }
                WorkspacePage {
                    tab:4;objectName:"page4"
                    Heading { title:"Эталоны";detail:"Индивидуальный стиль каждого аккаунта" }
                    GridLayout {
                        Layout.fillWidth:true;columns:2;columnSpacing:12;rowSpacing:12
                        Repeater {
                            model:[["Unison Muz","Локальный стиль","Inter Tight","#7656b8"],["Ruslan","Ember Noir","Russo One","#b57c58"],["Снег / чат","Frozen Memories · 60 FPS","Segoe UI","#5487bd"],["Green Music","Green Phantom · 30 FPS","Segoe UI","#338e76"]]
                            delegate:GlassPanel {
                                required property int index;required property var modelData
                                Layout.fillWidth:true;Layout.preferredHeight:180;corner:22;opticalEnabled:false;hoverable:true
                                ColumnLayout {
                                    anchors.fill:parent;anchors.margins:16;spacing:9
                                    RowLayout {
                                        Layout.fillWidth:true
                                        Rectangle { width:42;height:42;radius:12;color:modelData[3];Copy { anchors.centerIn:parent;text:modelData[0].charAt(0);font.pixelSize:20;font.weight:Font.Bold } }
                                        Copy { text:modelData[0];font.pixelSize:20;font.weight:Font.DemiBold;Layout.fillWidth:true }
                                    }
                                    Copy { text:modelData[1];color:win.ink.muted;font.pixelSize:14;Layout.fillWidth:true }
                                    Copy { text:"✓ "+modelData[2];color:"#8fcdb3";font.pixelSize:13 }
                                    Item { Layout.fillHeight:true }
                                    RowLayout { Layout.fillWidth:true;Item { Layout.fillWidth:true }
QuietButton { text:"Заменить шрифт";onClicked:win.notice="Демо: исходные стили не изменены." } }
                                }
                            }
                        }
                    }
                    Item { Layout.fillHeight:true }
                }
                WorkspacePage {
                    id:projectsPage;tab:5;objectName:"page5"
                    property int picked:-1
                    property var projects:[["Она не из тех","Green Music · 15 дек.","Готово"],["Она не из тех","Unison Muz · 15 дек.","Готово"],["Чудит","Green Music · 15 дек.","Готово"],["Юбочка","Unison Muz · 14 дек.","Без экспорта"],["Тайны","Green Music · 14 дек.","Готово"],["Хищная","Unison Muz · 13 дек.","Без экспорта"]]
                    Heading { title:"Проекты";detail:"История монтажа и готовые видео" }
                    RowLayout {
                        Layout.fillWidth:true;spacing:10
                        Repeater {
                            model:[["161","Всего проектов"],["138","Видео готово"],["23","Без экспорта"]]
                            delegate:GlassPanel {
                                required property var modelData
                                Layout.fillWidth:true;Layout.preferredHeight:82;corner:17;opticalEnabled:false
                                ColumnLayout { anchors.fill:parent;anchors.margins:13;spacing:4;Copy { text:modelData[0];font.pixelSize:28;font.weight:Font.DemiBold }
Copy { text:modelData[1];color:win.ink.muted;font.pixelSize:13 } }
                            }
                        }
                    }
                    SearchBox { id:projectSearch;Layout.fillWidth:true;placeholderText:"Найти проект" }
                    RowLayout { Layout.fillWidth:true
                        FilterBar { id:projectState;options:["Все","Готово","Без экспорта"] }
                        Item { Layout.fillWidth:true }
                        QuietButton { text:"Сбросить";onClicked:{projectState.current=0;projectSearch.clear()} }
                    }
                    Flickable {
                        Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentHeight:projectRows.height;ScrollBar.vertical:ScrollBar {}
                        Column { id:projectRows;width:parent.width-8;spacing:7
                            Repeater {
                                model:projectsPage.projects
                                delegate:DataRow {
                                    required property int index;required property var modelData
                                    visible:(modelData[0]+" "+modelData[1]).toLowerCase().indexOf(projectSearch.text.toLowerCase())>=0&&(projectState.current===0||modelData[2]===projectState.options[projectState.current])
                                    title:modelData[0];detail:modelData[1];status:modelData[2];picked:projectsPage.picked===index;onActivated:projectsPage.picked=index
                                }
                            }
                        }
                    }
                    RowLayout { Layout.fillWidth:true;Item { Layout.fillWidth:true }
QuietButton { text:"Редактор текста";enabled:projectsPage.picked>=0;onClicked:win.activeTab=3 }
QuietButton { text:"К отгрузке";prominent:true;enabled:projectsPage.picked>=0;onClicked:win.activeTab=6 } }
                }
                WorkspacePage {
                    id:deliveryPage;tab:6;objectName:"page6"
                    property bool automatic:false
                    property var readyVideos:["Юбочка","Она не из тех","Хищная","Тихий снег"]
                    property var sentVideos:["Тайны","Чудит"]
                    property var selectedVideos:[]
                    readonly property int selectionCount:selectedVideos.length
                    readonly property int readyCount:readyVideos.length
                    readonly property int sentCount:sentVideos.length
                    readonly property bool confirmationVisible:deliveryConfirm.visible
                    function toggleVideo(name) {
                        let next=selectedVideos.slice()
                        let at=next.indexOf(name)
                        if(at>=0)next.splice(at,1)
                        else next.push(name)
                        selectedVideos=next
                    }
                    function toggleAll() { selectedVideos=selectionCount===readyVideos.length?[]:readyVideos.slice() }
                    function demoSend() {
                        if(!selectionCount)return
                        const names=selectedVideos.slice()
                        sentVideos=sentVideos.concat(names)
                        readyVideos=readyVideos.filter(name=>names.indexOf(name)<0)
                        selectedVideos=[]
                        win.notice="Демо: "+win.projectLabel(names.length)+" отмечены отправленными. Telegram не подключён."
                    }
                    Heading { title:"Отгрузка";detail:"Подготовленные ролики для Telegram" }
                    GlassPanel {
                        Layout.fillWidth:true;Layout.preferredHeight:74;corner:20;opticalEnabled:false
                        RowLayout {
                            anchors.fill:parent;anchors.margins:14
                            Copy { text:"Режим отправки";font.pixelSize:16;font.weight:Font.DemiBold;Layout.fillWidth:true }
                            FilterBar { id:deliveryMode;options:["С проверкой","Автоматически"];onCurrentChanged:deliveryPage.automatic=current===1 }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth:true
                        Copy { text:"Готовые видео";font.pixelSize:22;font.weight:Font.DemiBold;Layout.fillWidth:true }
                        FilterBar { id:deliveryState;options:["Готово","Отправлено"];onCurrentChanged:deliveryPage.selectedVideos=[] }
                    }
                    RowLayout {
                        Layout.fillWidth:true;visible:deliveryState.current===0
                        QuietButton { objectName:"deliverySelectAll";text:deliveryPage.selectionCount===deliveryPage.readyVideos.length&&deliveryPage.readyVideos.length>0?"Снять выделение":"Выбрать все";enabled:deliveryPage.readyVideos.length>0;onClicked:deliveryPage.toggleAll() }
                        Copy { text:"Выбрано: "+deliveryPage.selectionCount+" из "+deliveryPage.readyVideos.length;font.pixelSize:14;color:win.ink.soft }
                        Item { Layout.fillWidth:true }
                        QuietButton { text:"Сбросить";enabled:deliveryPage.selectionCount>0;onClicked:deliveryPage.selectedVideos=[] }
                    }
                    Flickable {
                        Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentHeight:deliveryRows.height;ScrollBar.vertical:ScrollBar {}
                        Column {
                            id:deliveryRows;width:parent.width-8;spacing:7
                            Repeater {
                                model:deliveryState.current?deliveryPage.sentVideos:deliveryPage.readyVideos
                                delegate:DataRow {
                                    required property int index;required property string modelData
                                    objectName:"deliveryRow"+index
                                    title:modelData;detail:index%2===0?"Unison Muz · 1080p":"Green Music · 1080p";status:deliveryState.current?"Отправлено":"Готово";glyph:"send"
                                    selectable:deliveryState.current===0
                                    picked:selectable&&deliveryPage.selectedVideos.indexOf(modelData)>=0
                                    onActivated:if(selectable)deliveryPage.toggleVideo(modelData)
                                }
                            }
                            Copy { visible:deliveryState.current===0&&deliveryPage.readyVideos.length===0;text:"Все ролики отмечены отправленными";font.pixelSize:17;color:win.ink.muted }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth:true
                        Copy { text:"Демонстрация · Telegram не подключён";font.pixelSize:13;color:win.ink.muted;Layout.fillWidth:true }
                        QuietButton { objectName:"deliverySend";text:"Отправить ("+deliveryPage.selectionCount+")";fixedWidth:170;prominent:true;enabled:deliveryState.current===0&&deliveryPage.selectionCount>0;onClicked:deliveryConfirm.open() }
                    }
                    Popup {
                        id:deliveryConfirm
                        parent:Overlay.overlay
                        anchors.centerIn:parent
                        width:420; height:190
                        modal:true; focus:true; padding:20
                        closePolicy:Popup.CloseOnEscape
                        background:Rectangle { radius:20;color:"#272133";border.color:"#8b69b4" }
                        contentItem:ColumnLayout {
                            spacing:12
                            Copy {
                                text:"Отправка роликов"
                                font.pixelSize:22; font.weight:Font.DemiBold
                                Layout.fillWidth:true
                            }
                            Copy {
                                text:"Отметить выбранные ролики ("+deliveryPage.selectionCount+") как отправленные в демо?"
                                Layout.fillWidth:true; Layout.fillHeight:true
                                wrapMode:Text.WordWrap; font.pixelSize:16
                                elide:Text.ElideNone
                            }
                            RowLayout {
                                Layout.fillWidth:true; spacing:8
                                Item { Layout.fillWidth:true }
                                QuietButton { objectName:"deliveryCancel";text:"Отмена";onClicked:deliveryConfirm.close() }
                                QuietButton { objectName:"deliveryApprove";text:"Подтвердить";prominent:true;onClicked:{deliveryConfirm.close();deliveryPage.demoSend()} }
                            }
                        }
                    }
                }
                WorkspacePage {
                    tab:7;objectName:"page7"
                    Heading { title:"Обработка";detail:"Очередь задач" }
                    GlassPanel {
                        Layout.fillWidth:true;Layout.preferredHeight:145;corner:22;opticalEnabled:false
                        ColumnLayout {
                            anchors.fill:parent;anchors.margins:18;spacing:13
                            RowLayout { Layout.fillWidth:true;Glyph { glyph:"tasks" }
Copy { text:"Юбочка · Unison Muz";font.pixelSize:19;font.weight:Font.DemiBold;Layout.fillWidth:true }
Copy { text:"68%";font.pixelSize:22;font.weight:Font.DemiBold;color:"#c4a4ef" } }
                            Rectangle { Layout.fillWidth:true;height:8;radius:4;color:"#1cffffff";Rectangle { width:parent.width*0.68;height:8;radius:4;gradient:Gradient { orientation:Gradient.Horizontal;GradientStop { position:0;color:"#7350b9" }
GradientStop { position:1;color:"#bb96ec" } } } }
                            Copy { text:"Рендеринг · пример состояния";font.pixelSize:13;color:win.ink.muted }
                        }
                    }
                    Copy { text:"Последние задачи";font.pixelSize:21;font.weight:Font.DemiBold }
                    ColumnLayout {
                        Layout.fillWidth:true;spacing:7
                        DataRow { Layout.fillWidth:true;title:"Она не из тех";detail:"Экспорт · 1080p";status:"✓ Завершено";glyph:"check" }
                        DataRow { Layout.fillWidth:true;title:"Тайны";detail:"Подготовка субтитров";status:"✓ Завершено";glyph:"check" }
                    }
                    Item { Layout.fillHeight:true }
                }
                WorkspacePage {
                    tab:8;objectName:"settingsPage"
                    Heading { title:"Настройки";detail:"Интерфейс и предпочтения" }
                    GlassPanel {
                        Layout.fillWidth:true;Layout.preferredHeight:170;corner:22;opticalEnabled:false
                        ColumnLayout {
                            anchors.fill:parent;anchors.margins:16;spacing:12
                            Copy { text:"Внешний вид";font.pixelSize:21;font.weight:Font.DemiBold }
                            RowLayout { Layout.fillWidth:true;Copy { text:"Оптическое стекло";Layout.fillWidth:true }
QuietButton { text:win.glassEnabled?"Включено":"Выключено";selected:win.glassEnabled;onClicked:win.glassEnabled=!win.glassEnabled } }
                            RowLayout { Layout.fillWidth:true;Copy { text:"Движение фона";Layout.fillWidth:true }
QuietButton { text:win.motionEnabled?"Включено":"На паузе";selected:win.motionEnabled;onClicked:win.motionEnabled=!win.motionEnabled } }
                        }
                    }
                    GlassPanel {
                        Layout.fillWidth:true;Layout.preferredHeight:150;corner:22;opticalEnabled:false
                        ColumnLayout {
                            anchors.fill:parent;anchors.margins:16;spacing:12
                            Copy { text:"Монтаж и хранение";font.pixelSize:21;font.weight:Font.DemiBold }
                            RowLayout { Layout.fillWidth:true;Copy { text:"Экспорт после монтажа";Layout.fillWidth:true }
QuietButton { text:win.autoExport?"Включено":"Выключено";selected:win.autoExport;onClicked:win.autoExport=!win.autoExport } }
                            Copy { text:"Рабочие пути и подключения сохранены в стабильной программе.";color:win.ink.muted;font.pixelSize:13;Layout.fillWidth:true }
                        }
                    }
                    GlassPanel {
                        Layout.fillWidth:true;Layout.preferredHeight:104;corner:22;opticalEnabled:false
                        RowLayout {
                            anchors.fill:parent;anchors.margins:16;spacing:12
                            ColumnLayout {
                                Layout.fillWidth:true;spacing:6
                                Copy { text:"Обновления";font.pixelSize:21;font.weight:Font.DemiBold }
                                Copy { text:windowBridge.updateStatus;font.pixelSize:13;color:win.ink.muted;Layout.fillWidth:true;wrapMode:Text.WordWrap }
                            }
                            QuietButton { objectName:"checkUpdates";text:windowBridge.updateAvailable?"Открыть сборку":"Проверить обновления";prominent:true;enabled:!windowBridge.checking;onClicked:if(windowBridge.updateAvailable)windowBridge.openUpdate();else windowBridge.checkUpdates() }
                        }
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
    // Native resizing from all eight edges; not active in maximized mode.
    Repeater {
        model:[{x:0,y:0,w:8,h:win.height,e:Qt.LeftEdge,c:Qt.SizeHorCursor},
               {x:win.width-8,y:0,w:8,h:win.height,e:Qt.RightEdge,c:Qt.SizeHorCursor},
               {x:0,y:0,w:win.width,h:8,e:Qt.TopEdge,c:Qt.SizeVerCursor},
               {x:0,y:win.height-8,w:win.width,h:8,e:Qt.BottomEdge,c:Qt.SizeVerCursor},
               {x:0,y:0,w:12,h:12,e:Qt.LeftEdge|Qt.TopEdge,c:Qt.SizeFDiagCursor},
               {x:win.width-12,y:0,w:12,h:12,e:Qt.RightEdge|Qt.TopEdge,c:Qt.SizeBDiagCursor},
               {x:0,y:win.height-12,w:12,h:12,e:Qt.LeftEdge|Qt.BottomEdge,c:Qt.SizeBDiagCursor},
               {x:win.width-12,y:win.height-12,w:12,h:12,e:Qt.RightEdge|Qt.BottomEdge,c:Qt.SizeFDiagCursor}]
        delegate:MouseArea {
            required property var modelData
            x:modelData.x;y:modelData.y;width:modelData.w;height:modelData.h
            z:100;visible:!win.maximized;cursorShape:modelData.c
            onPressed:windowBridge.resizeWindow(modelData.e)
        }
    }
    onNoticeChanged: if(notice!=="") noticeTimer.restart()
    Timer { id:noticeTimer;interval:3500;onTriggered:win.notice="" }
}
