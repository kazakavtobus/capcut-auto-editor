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
    title: "TikTok Factory · "+windowBridge.appVersion
    readonly property bool unsavedCaptions:captionPage.dirty
    onClosing: function(event) { event.accepted=windowBridge.canClose(); if(event.accepted && captionPage.dirty){event.accepted=false;win.notice="Сохрани или сбрось изменения субтитров."} if(event.accepted) Qt.quit() }
    Connections { target:windowBridge; function onError(message) { win.notice=message } function onCaptionsRequired(key) { captionPage.load(key) } function onAlignmentReady(rows) { captionPage.applyDraft({rows:rows}); win.notice="Проверь новые тайминги перед сохранением." } }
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
    readonly property var live: windowBridge.state
    readonly property bool playing: !!live.playing
    readonly property real playhead: live.fraction || 0
    readonly property bool autoExport: !!live.autoExport
    readonly property int totalCount: (live.counts || []).reduce((a,b,i)=>a+((live.hidden || [])[i]?0:b),0)
    onActiveTabChanged: { if(activeTab===3&&captionPage.songKey&&win.live.activeSong!==captionPage.songKey)windowBridge.useSong(captionPage.songKey) }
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
    // The title bar owns the pointer from the press, not after a DragHandler
    // threshold. Explicit global coordinates avoid Qt/Windows system-move failures.
    component WindowDragArea: MouseArea {
        acceptedButtons:Qt.LeftButton
        preventStealing:true
        cursorShape:pressed?Qt.ClosedHandCursor:Qt.ArrowCursor
        onPressed:mouse=>{
            let p=mapToGlobal(mouse.x,mouse.y)
            windowBridge.beginWindowDrag(Math.round(p.x),Math.round(p.y))
        }
        onPositionChanged:mouse=>{
            if(!pressed)return
            let p=mapToGlobal(mouse.x,mouse.y)
            windowBridge.updateWindowDrag(Math.round(p.x),Math.round(p.y))
        }
        onReleased:windowBridge.endWindowDrag()
        onCanceled:windowBridge.endWindowDrag()
        onDoubleClicked:{windowBridge.endWindowDrag();win.toggleMaximize()}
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
    component GlassScrollBar: ScrollBar {
        id:bar
        policy:ScrollBar.AsNeeded
        implicitWidth:8
        padding:1
        minimumSize:0.06
        background:Rectangle { radius:4;color:"#0affffff" }
        contentItem:Rectangle { radius:3;color:bar.pressed?"#bda0e8":bar.hovered?"#9072bc":"#655478";opacity:bar.size<1?1:0 }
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
        property string imageUrl: ""
        radius:15; color:"#17151f"
        Image { id:artSource; anchors.fill:parent; source:picture.imageUrl; sourceSize:Qt.size(400,300); asynchronous:true; fillMode:Image.PreserveAspectCrop; visible:false }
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
        signal doubleActivated()
        width:parent?parent.width:0
        implicitHeight:62; height:implicitHeight; radius:14
        color:picked?"#48634891":rowHover.hovered?"#18ffffff":"#09ffffff"
        border.color:picked?"#83b99ce7":"#15ffffff"
        Behavior on color { ColorAnimation { duration:190 } }
        HoverHandler { id:rowHover }
        TapHandler { onTapped:dataRow.activated();onDoubleTapped:dataRow.doubleActivated() }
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
                WindowDragArea { objectName:"brandDragArea";anchors.fill:parent;z:2 }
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
                Copy { text: "Версия "+windowBridge.appVersion; font.pixelSize: 13; font.weight: Font.Medium; color: win.ink.soft }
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
                    WindowDragArea { objectName:"titleDragArea";anchors.fill:parent }
                }
                Rectangle { width: 7; height: 7; radius: 4; color: "#87c9ae" }
                Copy { text: win.live.busy?"Обработка":"Готово"; font.pixelSize: 13; color: win.ink.muted }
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
                                        {glyph:"media", value:String((win.live.metrics||[])[0]||0), title:"Медиатека", tab:1},
                                        {glyph:"songs", value:String((win.live.metrics||[])[1]||0), title:"Песни", tab:2},
                                        {glyph:"projects", value:String((win.live.metrics||[])[2]||0), title:"Проекты", tab:5}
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
                                enabled: !!win.live.hasAudio; onClicked: windowBridge.togglePlay()
                            }
                            ColumnLayout {
                                spacing: 5; Layout.preferredWidth: 188
                                Copy { text: win.live.title || "Выбери песню"; font.pixelSize: 19; font.weight: Font.DemiBold }
                                Copy { text: win.live.clock || "Добавь аудиофайл"; font.pixelSize: 13; color: win.ink.muted }
                            }
                            Item {
                                id: waveform
                                Layout.fillWidth: true; Layout.preferredHeight: 48
                                Row {
                                    anchors.fill: parent; spacing: 2
                                    Repeater {
                                        model: Math.max(1,(windowBridge.peaks||[]).length)
                                        Rectangle {
                                            required property int index
                                            width: Math.max(1,(waveform.width-2*Math.max(0,(windowBridge.peaks||[]).length-1))/Math.max(1,(windowBridge.peaks||[]).length))
                                            height: 3+((windowBridge.peaks||[])[index]||0)*42
                                            y: (waveform.height-height)/2; radius: 2
                                            color: index/Math.max(1,(windowBridge.peaks||[]).length) <= win.playhead ? "#d7b6ff" : "#80748e"
                                        }
                                    }
                                }
                                TapHandler { onTapped: windowBridge.seek(Math.max(0,Math.min(1,point.position.x/waveform.width))) }
                            }
                            QuietButton { text: "Из библиотеки"; onClicked: win.activeTab=2 }
                            QuietButton { text: "+"; onClicked: windowBridge.pickAudio() }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Copy { text: "Аккаунты"; font.pixelSize: 22; font.weight: Font.DemiBold }
                        Item { Layout.fillWidth: true }
                        QuietButton { text: "Управление"; enabled:!win.live.busy;onClicked: storagePopup.openSettings() }
                    }
                    Item {
                        id: accountRow
                        readonly property var visibleAccounts:(win.live.accounts||[]).map((name,i)=>({name:name,slot:i})).filter(a=>!(win.live.hidden||[])[a.slot])
                        Layout.fillWidth: true; Layout.preferredHeight: Math.max(0,Math.ceil(visibleAccounts.length/2)*86-8)
                        Repeater {
                            model: accountRow.visibleAccounts
                            delegate: GlassPanel {
                                id: accountCard
                                required property int index
                                required property var modelData
                                readonly property int slot:modelData.slot
                                x: (index%2) * (width + 13)
                                y: Math.floor(index/2)*86
                                width: accountRow.visibleAccounts.length===1?accountRow.width:(accountRow.width-13)/2
                                height: 78
                                corner: 22; hoverable: true; strength: 26; opticalEnabled: false
                                Rectangle {
                                    id: accountAvatar
                                    x: 15; anchors.verticalCenter: parent.verticalCenter
                                    width: 44; height: 44; radius: 13
                                    color: ["#7554b8","#a27358","#5487bd","#258b71"][accountCard.slot]; border.color: "#55ffffff"
                                    Copy { anchors.centerIn: parent; text: accountCard.modelData.name.charAt(0).toUpperCase(); font.pixelSize: 21; font.weight: Font.Bold }
                                }
                                Column {
                                    anchors.left: accountAvatar.right; anchors.leftMargin: 12
                                    anchors.right: accountStepper.left; anchors.rightMargin: 10
                                    anchors.verticalCenter: parent.verticalCenter; spacing: 5
                                    Copy { width: parent.width; text: accountCard.modelData.name; font.pixelSize: 18; font.weight: Font.DemiBold }
                                    Copy { width: parent.width; text: (win.live.hidden||[])[accountCard.slot]?"Скрыт":["Свой стиль","Ember Noir","Frozen Memories","Green Phantom"][accountCard.slot]; font.pixelSize: 13; color: win.ink.muted }
                                }
                                Item {
                                    id: accountStepper
                                    anchors.right: parent.right; anchors.rightMargin: 15
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: 142; height: 43
                                    QuietButton {
                                        x: 0; width: 42; height: 43; text: "−"; fixedWidth: 42
                                        enabled: !win.live.busy && !(win.live.hidden||[])[accountCard.slot]; onClicked: windowBridge.adjustCount(accountCard.slot,-1)
                                    }
                                    Copy {
                                        objectName: "accountCount"+accountCard.slot
                                        x: 52; width: 38; height: 43
                                        text: (win.live.counts||[])[accountCard.slot] || 0
                                        font.pixelSize: 22; font.weight: Font.DemiBold
                                        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                                    }
                                    QuietButton {
                                        x: 100; width: 42; height: 43; text: "+"; fixedWidth: 42
                                        enabled: !win.live.busy && !(win.live.hidden||[])[accountCard.slot]; onClicked: windowBridge.adjustCount(accountCard.slot,1)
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
                                onClicked: windowBridge.setAutoExport(!win.autoExport)
                                background: Rectangle {
                                    radius: 14; color: win.autoExport?"#9878d0":"#4a4654"
                                    Behavior on color { ColorAnimation { duration: 220 } }
                                    Rectangle { width:22;height:22;radius:11;y:3;x:win.autoExport?23:3;color:"#faf6ff";Behavior on x { NumberAnimation { duration:230;easing.type:Easing.OutCubic } } }
                                }
                            }
                            Copy { text: "Автоэкспорт"; font.pixelSize: 14 }
                            Item { Layout.fillWidth: true }
                            QuietButton { objectName: "createProjects"; text: "Создать "+win.projectLabel(win.totalCount); quantity: win.totalCount; fixedWidth: 258; prominent:true; Layout.preferredWidth: 258; Layout.minimumWidth: 258; Layout.maximumWidth: 258; Layout.preferredHeight: 50; enabled:win.totalCount>0 && !win.live.busy; onClicked:windowBridge.createProjects() }
                        }
                    }
                    Copy { text:"Недавние проекты";font.pixelSize:22;font.weight:Font.DemiBold }
                    RowLayout {
                        id: recentRow
                        objectName: "recentRow"
                        Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 105; spacing: 12
                        Repeater {
                            model: windowBridge.recent || []
                            delegate: Item {
                                required property int index
                                required property var modelData
                                Layout.fillWidth: true; Layout.fillHeight: true
                                SampleArt {
                                    id: recentArt
                                    objectName:"recentArt"+index
                                    anchors.top:parent.top; width:parent.width;height:Math.max(85,parent.height-50);radius:17
                                    imageUrl:modelData.image; border.color: "#25e2d5ff"
                                    Rectangle { anchors.bottom:parent.bottom; anchors.right:parent.right; anchors.margins:10; width:42;height:30;radius:9;color:"#a5181422"; Glyph { anchors.centerIn:parent;glyph:"play" } }
                                    HoverHandler { id:recentHover }
                                    Rectangle { anchors.fill:parent;radius:17;color:"#20ffffff";opacity:recentHover.hovered?1:0;Behavior on opacity { NumberAnimation { duration:220 } } }
                                    TapHandler { onTapped: windowBridge.openProject(modelData.path) }
                                }
                                Copy { x:2;y:recentArt.height+8;width:parent.width-4;text:modelData.name;font.pixelSize:15;font.weight:Font.DemiBold }
                                RowLayout {
                                    x:2; y:recentArt.height+30; width:parent.width-4; spacing: 6
                                    Rectangle { width: 7; height: 7; radius: 4; color: index===1 ? "#6ec6a6" : "#bfa2ee" }
                                    Copy { text: modelData.account; font.pixelSize:13; font.weight:Font.Medium; color:win.ink.soft; Layout.fillWidth:true }
                                    Copy { text:"";font.pixelSize:12;color:win.ink.muted }
                                }
                            }
                        }
                    }
                }

                WorkspacePage {
                    id:mediaPage; tab:1; objectName:"page1"
                    property string chosen:""
                    property var clips:windowBridge.media||[]
                    readonly property var selectedClip:clips.find(x=>x.id===chosen)
                    Heading { title:"Медиатека"; detail:"Фрагменты для новых роликов"; actionText:"＋ Добавить"; onAction:windowBridge.importMedia(false) }
                    RowLayout {
                        Layout.fillWidth:true
                        SearchBox { id:mediaSearch; Layout.fillWidth:true; placeholderText:"Найти фрагмент" }
                        QuietButton { text:"Папка";enabled:!win.live.busy;onClicked:windowBridge.importMedia(true) }
                        QuietButton { text:mediaOrder.current?"Сначала старые":"Сначала новые"; onClicked:mediaOrder.current=1-mediaOrder.current }
                    }
                    FilterBar { id:mediaOrder; visible:false; options:["Новые","Старые"] }
                    Flickable {
                        Layout.fillWidth:true; Layout.fillHeight:true; clip:true; contentHeight:mediaGrid.height
                        ScrollBar.vertical:GlassScrollBar {}
                        GridLayout {
                            id:mediaGrid; width:parent.width-8; columns:width>950?4:3; rowSpacing:12; columnSpacing:12
                            Repeater {
                                model:mediaOrder.current?mediaPage.clips.slice().reverse():mediaPage.clips
                                delegate:Item {
                                    required property int index
                                    required property var modelData
                                    visible: modelData.name.toLowerCase().indexOf(mediaSearch.text.toLowerCase())>=0
                                    Layout.fillWidth:true; Layout.preferredHeight:mediaGrid.columns===4?174:185
                                    SampleArt { id:thumb; width:parent.width; height:parent.height-43; imageUrl:modelData.image }
                                    Rectangle { anchors.fill:thumb; radius:15; color:"transparent"; border.width:mediaPage.chosen===modelData.id?2:1; border.color:mediaPage.chosen===modelData.id?"#b998ee":"#29ffffff" }
                                    Rectangle { anchors.right:thumb.right;anchors.bottom:thumb.bottom;anchors.margins:8;width:49;height:25;radius:8;color:"#a015111d";Copy { anchors.centerIn:parent;text:String(modelData.duration)+" с";font.pixelSize:12 } }
                                    Copy { y:thumb.height+8; width:parent.width; text:modelData.name; font.pixelSize:15;font.weight:Font.DemiBold }
                                    Copy { y:thumb.height+28; text:modelData.enabled?"Активен":"Отключён"; color:win.ink.muted;font.pixelSize:12 }
                                    TapHandler { onTapped:mediaPage.chosen=modelData.id; onDoubleTapped:windowBridge.enableClip(modelData.id,!modelData.enabled) }
                                }
                            }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth:true
                        QuietButton { text:"Предпросмотр";enabled:!!mediaPage.selectedClip;onClicked:windowBridge.previewClip(mediaPage.chosen) }
                        QuietButton { text:mediaPage.selectedClip&&mediaPage.selectedClip.enabled?"Исключить":"Включить";enabled:!!mediaPage.selectedClip&&!win.live.busy;onClicked:windowBridge.enableClip(mediaPage.chosen,!mediaPage.selectedClip.enabled) }
                        Item { Layout.fillWidth:true }
                        QuietButton { text:"Переименовать";enabled:!!mediaPage.selectedClip&&!win.live.busy;onClicked:windowBridge.renameClip(mediaPage.chosen) }
                        QuietButton { text:"Удалить";enabled:!!mediaPage.selectedClip&&!win.live.busy;onClicked:windowBridge.removeClip(mediaPage.chosen) }
                    }
                }
                WorkspacePage {
                    id:songsPage; tab:2;objectName:"page2"
                    property string selectedSong:""
                    property var tracks:windowBridge.songs||[]
                    readonly property var selectedTrack:tracks.find(x=>x[3]===selectedSong)
                    Heading { title:"Песни";detail:"Треки и сохранённые тексты"; actionText:"＋ Добавить";onAction:{if(windowBridge.pickAudio()){songsPage.selectedSong=win.live.activeSong;win.notice="Песня добавлена в библиотеку."}} }
                    RowLayout { Layout.fillWidth:true
                        SearchBox { id:songSearch;Layout.fillWidth:true;placeholderText:"Найти песню" }
                        FilterBar { id:songFilter;options:["Все","Проверено","Черновики"] }
                        QuietButton { text:"Сбросить";onClicked:{songFilter.current=0;songSearch.clear()} }
                    }
                    Flickable {
                        Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentHeight:songRows.height
                        ScrollBar.vertical:GlassScrollBar {}
                        Column {
                            id:songRows;width:parent.width-8;spacing:7
                            Repeater {
                                model:songsPage.tracks
                                delegate:DataRow {
                                    required property int index;required property var modelData
                                    visible:modelData[0].toLowerCase().indexOf(songSearch.text.toLowerCase())>=0 && (songFilter.current===0 || modelData[2]===(songFilter.current===1))
                                    title:modelData[0];detail:modelData[1];status:modelData[2]?"✓ Проверено":"Черновик";glyph:"songs";picked:songsPage.selectedSong===modelData[3]
                                    onActivated:songsPage.selectedSong=modelData[3]
                                    onDoubleActivated:{songsPage.selectedSong=modelData[3];if(windowBridge.useSong(modelData[3]))win.activeTab=0}
                                }
                            }
                        }
                    }
                    RowLayout { Layout.fillWidth:true; Item { Layout.fillWidth:true }
                        QuietButton { text:"Переименовать";enabled:!!songsPage.selectedTrack&&!win.live.busy;onClicked:windowBridge.renameSong(songsPage.selectedSong) }
                        QuietButton { text:"Удалить запись";enabled:!!songsPage.selectedTrack&&!win.live.busy&&!(captionPage.dirty&&captionPage.songKey===songsPage.selectedSong);onClicked:{windowBridge.removeSong(songsPage.selectedSong);if(!songsPage.selectedTrack&&captionPage.songKey===songsPage.selectedSong){captionPage.songKey="";captionPage.title="Выбери песню в библиотеке";captionPage.duration=0;phrases.clear()}} }
                        QuietButton { text:"Выбрать для монтажа";enabled:!!songsPage.selectedTrack&&!win.live.busy;onClicked:if(windowBridge.useSong(songsPage.selectedSong))win.activeTab=0 }
                        QuietButton { text:"Редактировать текст";enabled:!!songsPage.selectedTrack&&!win.live.busy;prominent:true;onClicked:captionPage.load(songsPage.selectedSong) }
                    }
                }
                WorkspacePage {
                    id:captionPage;tab:3;objectName:"page3"
                    property int selectedPhrase:0
                    readonly property real cursor:win.playhead
                    property string songKey:""
                    property string projectPath:""
                    property string title:"Выбери песню в библиотеке"
                    property real duration:0
                    property bool dirty:false
                    property real zoom:1
                    // Drag from a fixed press snapshot, including neighboring boundaries.
                    // Adjacent captions may share a boundary; moving it adjusts both.
                    function dragSnapshot(i) {
                        if(i<0||i>=phrases.count)return null
                        let p=phrases.get(i),prev=i>0?phrases.get(i-1):null,next=i+1<phrases.count?phrases.get(i+1):null
                        return {i:i,a:Number(p.start),b:Number(p.end),
                                pa:prev?Number(prev.start):0,pb:prev?Number(prev.end):0,
                                na:next?Number(next.start):duration,nb:next?Number(next.end):duration,
                                hasPrev:!!prev,hasNext:!!next}
                    }
                    function dragTiming(s,edge,delta) {
                        if(!s||win.live.busy||!isFinite(delta)||s.i>=phrases.count)return
                        const minLength=0.02
                        let a=s.a,b=s.b
                        let lower=s.hasPrev?Math.min(s.a,s.pa+minLength):0
                        let upper=s.hasNext?Math.max(s.b,s.nb-minLength):duration
                        if(edge==="start")a=Math.max(lower,Math.min(b-minLength,a+delta))
                        else if(edge==="end")b=Math.max(a+minLength,Math.min(upper,b+delta))
                        else {
                            let shift=Math.max(lower-a,Math.min(upper-b,delta))
                            a+=shift;b+=shift
                        }
                        if(!isFinite(a)||!isFinite(b)||a<0||b>duration+0.001||b<=a)return
                        // Restore previous edges from the press snapshot when dragging back.
                        if(s.hasPrev)phrases.setProperty(s.i-1,"end",Math.min(s.pb,a).toFixed(3))
                        if(s.hasNext)phrases.setProperty(s.i+1,"start",Math.max(s.na,b).toFixed(3))
                        phrases.setProperty(s.i,"start",a.toFixed(3))
                        phrases.setProperty(s.i,"end",b.toFixed(3))
                        dirty=true
                    }
                    function mark(edge) {
                        if(selectedPhrase>=phrases.count||!duration||win.live.activeSong!==songKey)return
                        const i=selectedPhrase, p=phrases.get(i)
                        let t=cursor*duration
                        dragTiming(dragSnapshot(i),edge,t-Number(p[edge]))
                    }
                    function load(key) {
                        if(win.live.busy)return
                        if(dirty) { win.notice="Сначала сохрани текущие правки или нажми «Сбросить»."; return }
                        const record=windowBridge.loadCaptions(key)
                        if(!record.key)return
                        projectPath="";songKey=record.key; title=record.title; duration=record.duration; phrases.clear()
                        for(let row of record.rows)phrases.append(row)
                        selectedPhrase=0;dirty=false;win.activeTab=3
                    }
                    function loadProject(path) {
                        if(dirty||win.live.busy){win.notice="Сначала закончи текущие правки.";return}
                        const record=windowBridge.loadProjectCaptions(path)
                        if(!record.key)return
                        projectPath=path;songKey=record.key;title=record.title;duration=record.duration;phrases.clear()
                        for(let row of record.rows)phrases.append(row)
                        selectedPhrase=0;dirty=false;win.activeTab=3
                    }
                    function currentRows() {
                        const rows=[]
                        for(let i=0;i<phrases.count;i++){let p=phrases.get(i);rows.push({uid:p.uid||"",start:p.start,end:p.end,phrase:p.phrase})}
                        return rows
                    }
                    function applyDraft(record) {
                        if(!record.rows)return
                        phrases.clear();for(let row of record.rows)phrases.append(row)
                        selectedPhrase=0;dirty=true
                    }
                    function save() {
                        if(!songKey||win.live.busy)return
                        const rows=currentRows()
                        if(projectPath?windowBridge.saveProjectCaptions(projectPath,rows):windowBridge.saveCaptions(songKey,rows)){dirty=false;if(projectPath)loadProject(projectPath);win.notice="Проверенный текст сохранён."}
                    }
                    Heading { title:captionPage.projectPath?"Субтитры проекта":"Редактор субтитров";detail:captionPage.title;actionText:captionPage.songKey?"Сохранить":"";onAction:captionPage.save() }
                    RowLayout { Layout.fillWidth:true
                        QuietButton { text:"Выбрать песню";onClicked:win.activeTab=2 }
                        QuietButton { text:"Сбросить";enabled:captionPage.dirty&&!win.live.busy;onClicked:{captionPage.dirty=false;if(captionPage.projectPath)captionPage.loadProject(captionPage.projectPath);else captionPage.load(captionPage.songKey)} }
                        QuietButton { text:"Вставить текст";enabled:!!captionPage.songKey&&!win.live.busy&&!captionPage.dirty;onClicked:lyricsPopup.open() }
                        QuietButton { text:"Импорт SRT";enabled:!!captionPage.songKey&&!win.live.busy&&!captionPage.dirty;onClicked:captionPage.applyDraft(windowBridge.draftCaptions(captionPage.songKey,"")) }
                        QuietButton { text:"Начало здесь";enabled:phrases.count>0&&!win.live.busy;onClicked:captionPage.mark("start") }
                        QuietButton { text:"Конец здесь";enabled:phrases.count>0&&!win.live.busy;onClicked:captionPage.mark("end") }
                    }
                    ListModel { id:phrases }
                    RowLayout { Layout.fillWidth:true
                        QuietButton { text:"WhisperX · уточнить тайминги";enabled:phrases.count>0&&!win.live.busy;onClicked:windowBridge.alignCaptions(captionPage.songKey,captionPage.currentRows()) }
                        Copy { text:win.live.busy?win.live.task||"":"";Layout.fillWidth:true;font.pixelSize:13;color:win.ink.muted }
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
                                ScrollBar.vertical:GlassScrollBar {}
                                Column {
                                    id:phraseRows;width:parent.width-6;spacing:6
                                    Repeater {
                                        model:phrases
                                        delegate:Rectangle {
                                            id:phraseRow
                                            enabled:!win.live.busy
                                            required property int index; required property string start;required property string end;required property string phrase
                                            width:parent.width;height:48;radius:12
                                            color:captionPage.selectedPhrase===index?"#3b7651ad":"#0cffffff"
                                            border.color:captionPage.selectedPhrase===index?"#77bda0eb":"#18ffffff"
                                            Behavior on color { ColorAnimation { duration:180 } }
                                            RowLayout {
                                                anchors.fill:parent;anchors.margins:5;spacing:5
                                                CaptionField { text:phraseRow.start;Layout.preferredWidth:85;Layout.fillHeight:true;onActiveFocusChanged:if(activeFocus)captionPage.selectedPhrase=phraseRow.index;onEditingFinished:{if(text!==phraseRow.start){phrases.setProperty(phraseRow.index,"start",text);captionPage.dirty=true}} }
                                                CaptionField { text:phraseRow.end;Layout.preferredWidth:85;Layout.fillHeight:true;onActiveFocusChanged:if(activeFocus)captionPage.selectedPhrase=phraseRow.index;onEditingFinished:{if(text!==phraseRow.end){phrases.setProperty(phraseRow.index,"end",text);captionPage.dirty=true}} }
                                                CaptionField { text:phraseRow.phrase;Layout.fillWidth:true;Layout.fillHeight:true;onActiveFocusChanged:if(activeFocus)captionPage.selectedPhrase=phraseRow.index;onEditingFinished:{if(text!==phraseRow.phrase){phrases.setProperty(phraseRow.index,"phrase",text);captionPage.dirty=true}} }
                                            }
                                        }
                                    }
                                }
                            }
                            RowLayout {
                                Layout.fillWidth:true
                                QuietButton { text:"＋ Фраза";enabled:!!captionPage.songKey&&!win.live.busy;onClicked:{let a=phrases.count?Number(phrases.get(phrases.count-1).end):0;if(!isFinite(a)||a>=captionPage.duration){win.notice="Нет свободного времени для фразы.";return}phrases.append({uid:"",start:a.toFixed(3),end:Math.min(captionPage.duration,a+1).toFixed(3),phrase:"Новая фраза"});captionPage.selectedPhrase=phrases.count-1;captionPage.dirty=true} }
                                QuietButton { text:"Удалить";enabled:phrases.count>0&&!win.live.busy;onClicked:{phrases.remove(captionPage.selectedPhrase);captionPage.selectedPhrase=Math.max(0,Math.min(captionPage.selectedPhrase,phrases.count-1));captionPage.dirty=true} }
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
                                        radius:13;imageUrl:(windowBridge.media||[]).length?windowBridge.media[0].image:""
                                        Copy { anchors.centerIn:parent;width:parent.width-20;text:captionPage.selectedPhrase<phrases.count?phrases.get(captionPage.selectedPhrase).phrase:"";font.pixelSize:Math.min(20,parent.width/9);font.weight:Font.Bold;wrapMode:Text.WordWrap;horizontalAlignment:Text.AlignHCenter;style:Text.Outline;styleColor:"#18121e" }
                                    }
                                }
                                QuietButton { text:win.playing?"Ⅱ  Пауза":"▶  Слушать";enabled:!!captionPage.songKey&&win.live.activeSong===captionPage.songKey;Layout.fillWidth:true;onClicked:windowBridge.togglePlay() }
                            }
                        }
                    }
                    GlassPanel {
                        Layout.fillWidth:true;Layout.preferredHeight:192;corner:18;opticalEnabled:false
                        ColumnLayout {
                            anchors.fill:parent;anchors.margins:12;spacing:7
                            RowLayout { Layout.fillWidth:true;Copy { text:"Таймлайн";font.pixelSize:14;font.weight:Font.DemiBold }
                                QuietButton { text:"−";fixedWidth:32;implicitHeight:30;enabled:captionPage.zoom>1;onClicked:captionPage.zoom=Math.max(1,captionPage.zoom/2) }
                                Copy { text:captionPage.zoom+"×";font.pixelSize:13;color:win.ink.muted }
                                QuietButton { text:"+";fixedWidth:32;implicitHeight:30;enabled:captionPage.zoom<8;onClicked:captionPage.zoom=Math.min(8,captionPage.zoom*2) }
                                Item { Layout.fillWidth:true }
                                Copy { text:(captionPage.cursor*captionPage.duration).toFixed(1)+" / "+captionPage.duration.toFixed(1)+" с";font.pixelSize:13;color:win.ink.muted }
                            }
                            Flickable {
                                id:timelineViewport
                                Layout.fillWidth:true;Layout.fillHeight:true;clip:true
                                contentWidth:timeline.width;contentHeight:timeline.height
                                flickableDirection:Flickable.HorizontalFlick
                                interactive:false
                                ScrollBar.horizontal:GlassScrollBar { policy:ScrollBar.AsNeeded }
                                Item {
                                id:timeline;width:timelineViewport.width*captionPage.zoom;height:78
                                clip:true
                                Row {
                                    width:parent.width;height:36;spacing:0
                                    Repeater {
                                        model:(win.live.activeSong===captionPage.songKey?windowBridge.peaks:[])||[]
                                        delegate:Rectangle {
                                            required property int index;required property var modelData
                                            width:timeline.width/Math.max(1,(windowBridge.peaks||[]).length)
                                            height:Math.max(2,Math.min(36,Number(modelData)*36))
                                            y:(36-height)/2;color:"#766092";radius:1
                                        }
                                    }
                                }
                                MouseArea { width:parent.width;height:36;enabled:captionPage.duration>0&&win.live.activeSong===captionPage.songKey
                                    onPressed:mouse=>windowBridge.seek(Math.max(0,Math.min(1,mouse.x/width)))
                                    onPositionChanged:mouse=>{if(pressed)windowBridge.seek(Math.max(0,Math.min(1,mouse.x/width)))}
                                }
                                Repeater {
                                    model:phrases
                                    delegate:Rectangle {
                                        id:segment
                                        required property int index;required property string start;required property string end;required property string phrase
                                        readonly property real a:Number(start)
                                        readonly property real b:Number(end)
                                        visible:isFinite(a)&&isFinite(b)&&a>=0&&b>a&&captionPage.duration>0
                                        x:timeline.width*a/Math.max(0.001,captionPage.duration)
                                        y:40;width:Math.max(2,timeline.width*(b-a)/Math.max(0.001,captionPage.duration));height:34;radius:6
                                        color:captionPage.selectedPhrase===index?"#966ccf":"#5f466e"
                                        border.color:captionPage.selectedPhrase===index?"#e0c7ff":"#9475b0";clip:true
                                        Copy { anchors.centerIn:parent;width:Math.max(0,parent.width-18);text:segment.phrase;font.pixelSize:11;horizontalAlignment:Text.AlignHCenter }
                                        MouseArea {
                                            anchors.fill:parent;anchors.leftMargin:Math.min(12,segment.width*0.25);anchors.rightMargin:Math.min(12,segment.width*0.25)
                                            enabled:!win.live.busy;preventStealing:true;cursorShape:pressed?Qt.ClosedHandCursor:Qt.OpenHandCursor
                                            property var snapshot:null
                                            property real pressX:0
                                            property bool moved:false
                                            onPressed:mouse=>{
                                                captionPage.selectedPhrase=segment.index
                                                snapshot=captionPage.dragSnapshot(segment.index)
                                                pressX=mapToItem(timeline,mouse.x,mouse.y).x
                                                moved=false
                                            }
                                            onPositionChanged:mouse=>{
                                                if(!pressed||!snapshot||timeline.width<=0)return
                                                let dx=mapToItem(timeline,mouse.x,mouse.y).x-pressX
                                                if(Math.abs(dx)>=2)moved=true
                                                if(moved)captionPage.dragTiming(snapshot,"move",dx*captionPage.duration/timeline.width)
                                            }
                                            onReleased:if(!moved&&win.live.activeSong===captionPage.songKey)windowBridge.seek(segment.a/captionPage.duration)
                                        }
                                        Repeater {
                                            model:["start","end"]
                                            delegate:Rectangle {
                                                required property string modelData
                                                width:Math.min(12,segment.width*0.25);height:segment.height;radius:3;color:"#d6b7fb"
                                                x:modelData==="start"?0:segment.width-width
                                                MouseArea {
                                                    id:edgeDrag
                                                    anchors.fill:parent;cursorShape:Qt.SizeHorCursor
                                                    enabled:!win.live.busy;preventStealing:true
                                                    property var snapshot:null
                                                    property real pressX:0
                                                    onPressed:mouse=>{
                                                        captionPage.selectedPhrase=segment.index
                                                        snapshot=captionPage.dragSnapshot(segment.index)
                                                        pressX=mapToItem(timeline,mouse.x,mouse.y).x
                                                    }
                                                    onPositionChanged:mouse=>{
                                                        if(!pressed||!snapshot||timeline.width<=0)return
                                                        let delta=(mapToItem(timeline,mouse.x,mouse.y).x-pressX)*captionPage.duration/timeline.width
                                                        captionPage.dragTiming(snapshot,modelData,delta)
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                                Rectangle { x:Math.min(timeline.width-2,timeline.width*captionPage.cursor);width:2;height:timeline.height;radius:1;color:"#e9d8ff";Behavior on x { NumberAnimation { duration:100 } } }
                                }
                            }
                                Slider {
                                    id: scrubber
                                    Layout.fillWidth:true;Layout.preferredHeight:22;from:0;to:1;value:captionPage.cursor;enabled:win.live.activeSong===captionPage.songKey;onMoved:windowBridge.seek(value)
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
                WorkspacePage {
                    tab:4;objectName:"page4"
                    Heading { title:"Эталоны";detail:"Индивидуальный стиль каждого аккаунта" }
                    GridLayout {
                        Layout.fillWidth:true;columns:2;columnSpacing:12;rowSpacing:12
                        Repeater {
                            model:(win.live.accounts||[]).map((name,i)=>[name,(win.live.profileStyles||[])[i]||"",(win.live.profileFonts||[])[i]||"",["#7656b8","#b57c58","#5487bd","#338e76"][i]])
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
                                    Copy { text:modelData[2];color:"#8fcdb3";font.pixelSize:13 }
                                    Item { Layout.fillHeight:true }
                                    RowLayout { Layout.fillWidth:true;Item { Layout.fillWidth:true }
QuietButton { text:"Импорт ZIP";visible:index===0;enabled:!win.live.busy;onClicked:windowBridge.importStyle() }
QuietButton { text:"Заменить шрифт";enabled:!win.live.busy;onClicked:windowBridge.profileFont(index) } }
                                }
                            }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth:true
                        Copy { text:win.live.lut||"LUT";Layout.fillWidth:true;font.pixelSize:14;color:win.ink.muted }
                        QuietButton { text:"Выбрать LUT";enabled:!win.live.busy;onClicked:windowBridge.chooseLut() }
                    }
                    Item { Layout.fillHeight:true }
                }
                WorkspacePage {
                    id:projectsPage;tab:5;objectName:"page5"
                    property string picked:""
                    property var projects:windowBridge.projects||[]
                    readonly property var selectedProject:projects.find(x=>x[3]===picked)
                    Heading { title:"Проекты";detail:"История монтажа и готовые видео" }
                    RowLayout {
                        Layout.fillWidth:true;spacing:10
                        Repeater {
                            model:[[String(projectsPage.projects.length),"Всего проектов"],[String(projectsPage.projects.filter(x=>x[2]==="Готово").length),"Видео готово"],[String(projectsPage.projects.filter(x=>x[2]==="Без экспорта").length),"Без экспорта"]]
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
                        FilterBar { id:projectState;options:["Все","Готово","Без экспорта","Нет папки"] }
                        Item { Layout.fillWidth:true }
                        QuietButton { text:"Сбросить";onClicked:{projectState.current=0;projectSearch.clear()} }
                    }
                    Flickable {
                        Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentHeight:projectRows.height;ScrollBar.vertical:GlassScrollBar {}
                        Column { id:projectRows;width:parent.width-8;spacing:7
                            Repeater {
                                model:projectsPage.projects
                                delegate:DataRow {
                                    required property int index;required property var modelData
                                    visible:(modelData[0]+" "+modelData[1]).toLowerCase().indexOf(projectSearch.text.toLowerCase())>=0&&(projectState.current===0||modelData[2]===projectState.options[projectState.current])
                                    title:modelData[0];detail:modelData[1];status:modelData[2];picked:projectsPage.picked===modelData[3];onActivated:projectsPage.picked=modelData[3]
                                }
                            }
                        }
                    }
                    RowLayout { Layout.fillWidth:true;Item { Layout.fillWidth:true }
QuietButton { text:"Открыть папку";enabled:!!projectsPage.selectedProject&&projectsPage.selectedProject[2]!=="Нет папки";onClicked:windowBridge.openProject(projectsPage.picked) }
QuietButton { text:"Субтитры";enabled:!!projectsPage.selectedProject&&projectsPage.selectedProject[2]!=="Нет папки"&&!win.live.busy;onClicked:captionPage.loadProject(projectsPage.picked) }
QuietButton { text:"Смотреть MP4";enabled:!!projectsPage.selectedProject&&projectsPage.selectedProject[2]==="Готово";onClicked:windowBridge.openVideo(projectsPage.picked) }
QuietButton { text:"Рендер";prominent:true;enabled:!!projectsPage.selectedProject&&projectsPage.selectedProject[2]!=="Нет папки"&&!win.live.busy;onClicked:windowBridge.renderProject(projectsPage.picked) } }
                }
                WorkspacePage {
                    id:deliveryPage;tab:6;objectName:"page6"
                    property bool automatic:false
                    property var readyVideos:Object.keys(windowBridge.deliveries||{}).filter(x=>windowBridge.deliveries[x].state==="ready")
                    property var sentVideos:Object.keys(windowBridge.deliveries||{}).filter(x=>windowBridge.deliveries[x].state==="sent")
                    property var selectedVideos:[]
                    onReadyVideosChanged: selectedVideos=(selectedVideos||[]).filter(x=>readyVideos.indexOf(x)>=0)
                    property var problemVideos:Object.keys(windowBridge.deliveries||{}).filter(x=>["pending","reexport"].indexOf(windowBridge.deliveries[x].state)>=0)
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
                    function sendSelected() {
                        if(!selectionCount)return
                        windowBridge.send(selectedVideos)
                        selectedVideos=[]
                    }
                    Heading { title:"Отгрузка";detail:"Подготовленные ролики для Telegram";actionText:"Настроить Telegram";onAction:telegramPopup.openSettings() }
                    GlassPanel {
                        Layout.fillWidth:true;Layout.preferredHeight:74;corner:20;opticalEnabled:false
                        RowLayout {
                            anchors.fill:parent;anchors.margins:14
                            Copy { text:"Режим отправки";font.pixelSize:16;font.weight:Font.DemiBold;Layout.fillWidth:true }
                            QuietButton { text:win.live.automatic?"Автоматически":"С проверкой";onClicked:windowBridge.deliveryMode(win.live.automatic?0:1) }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth:true
                        Copy { text:"Готовые видео";font.pixelSize:22;font.weight:Font.DemiBold;Layout.fillWidth:true }
                        FilterBar { id:deliveryState;options:["Готово","Отправлено","Проверить"];onCurrentChanged:deliveryPage.selectedVideos=[] }
                    }
                    RowLayout {
                        Layout.fillWidth:true
                        QuietButton { text:"Обновить";enabled:!win.live.busy;onClicked:windowBridge.refresh() }
                        QuietButton { text:win.live.showArchive?"Скрыть архив":"Архив";selected:!!win.live.showArchive;enabled:!win.live.busy;onClicked:windowBridge.showArchive(!win.live.showArchive) }
                        QuietButton { text:"Очистить список";enabled:!win.live.busy;onClicked:windowBridge.clearExports() }
                        Item { Layout.fillWidth:true }
                        QuietButton { text:"＋ MP4";enabled:!win.live.busy;onClicked:manualVideoPopup.open() }
                        QuietButton { text:"Папка видео";onClicked:windowBridge.openExportFolder() }
                    }
                    RowLayout {
                        Layout.fillWidth:true;visible:deliveryState.current===0
                        QuietButton { objectName:"deliverySelectAll";text:deliveryPage.selectionCount===deliveryPage.readyVideos.length&&deliveryPage.readyVideos.length>0?"Снять выделение":"Выбрать все";enabled:deliveryPage.readyVideos.length>0;onClicked:deliveryPage.toggleAll() }
                        Copy { text:"Выбрано: "+deliveryPage.selectionCount+" из "+deliveryPage.readyVideos.length;font.pixelSize:14;color:win.ink.soft }
                        Item { Layout.fillWidth:true }
                        QuietButton { text:"Сбросить";enabled:deliveryPage.selectionCount>0;onClicked:deliveryPage.selectedVideos=[] }
                    }
                    Flickable {
                        Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentHeight:deliveryRows.height;ScrollBar.vertical:GlassScrollBar {}
                        Column {
                            id:deliveryRows;width:parent.width-8;spacing:7
                            Repeater {
                                model:deliveryState.current===2?deliveryPage.problemVideos:deliveryState.current===1?deliveryPage.sentVideos:deliveryPage.readyVideos
                                delegate:DataRow {
                                    required property int index;required property string modelData
                                    objectName:"deliveryRow"+index
                                    title:((windowBridge.deliveries||{})[modelData]||{}).name||"";detail:(((windowBridge.deliveries||{})[modelData]||{}).account||"")+" · "+(((windowBridge.deliveries||{})[modelData]||{}).date||"");status:deliveryState.current===2?(((windowBridge.deliveries||{})[modelData]||{}).state==="reexport"?"Нужен рендер":"Проверить отправку"):deliveryState.current===1?"Отправлено":"Готово";glyph:"send"
                                    selectable:deliveryState.current===0
                                    picked:selectable&&deliveryPage.selectedVideos.indexOf(modelData)>=0
                                    onActivated:if(selectable)deliveryPage.toggleVideo(modelData)
                                }
                            }
                            Copy { visible:deliveryState.current===0&&deliveryPage.readyVideos.length===0;text:"Нет готовых роликов";font.pixelSize:17;color:win.ink.muted }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth:true
                        Copy { text:win.live.deliveryTask||"Выбери ролики для отправки";font.pixelSize:13;color:win.ink.muted;Layout.fillWidth:true }
                        QuietButton { objectName:"deliverySend";text:"Отправить ("+deliveryPage.selectionCount+")";fixedWidth:170;prominent:true;enabled:deliveryState.current===0&&deliveryPage.selectionCount>0&&!win.live.busy;onClicked:deliveryConfirm.open() }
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
                                text:"Подготовить "+deliveryPage.selectionCount+" роликов к отправке? Далее подтверждение с реальными Chat ID."
                                Layout.fillWidth:true; Layout.fillHeight:true
                                wrapMode:Text.WordWrap; font.pixelSize:16
                                elide:Text.ElideNone
                            }
                            RowLayout {
                                Layout.fillWidth:true; spacing:8
                                Item { Layout.fillWidth:true }
                                QuietButton { objectName:"deliveryCancel";text:"Отмена";onClicked:deliveryConfirm.close() }
                                QuietButton { objectName:"deliveryApprove";text:"Подтвердить";prominent:true;onClicked:{deliveryConfirm.close();deliveryPage.sendSelected()} }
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
Copy { text:win.live.title||"Текущая задача";font.pixelSize:19;font.weight:Font.DemiBold;Layout.fillWidth:true }
Copy { text:win.live.progress<0?"…":String(win.live.progress||0)+"%";font.pixelSize:22;font.weight:Font.DemiBold;color:"#c4a4ef" } }
                            Rectangle { Layout.fillWidth:true;height:8;radius:4;color:"#1cffffff";Rectangle { width:parent.width*Math.max(0,(win.live.progress||0)/100);height:8;radius:4;gradient:Gradient { orientation:Gradient.Horizontal;GradientStop { position:0;color:"#7350b9" }
GradientStop { position:1;color:"#bb96ec" } } } }
                            Copy { text:win.live.task||"Нет активных задач";font.pixelSize:13;color:win.ink.muted }
                        }
                    }
                    Copy { text:win.live.batchTask||"Время партии появится после запуска";font.pixelSize:14;color:win.ink.muted;Layout.fillWidth:true;wrapMode:Text.WordWrap }
                    Copy { text:"Журнал обработки";font.pixelSize:21;font.weight:Font.DemiBold }
                    ScrollView { ScrollBar.vertical:GlassScrollBar {}
                        Layout.fillWidth:true;Layout.fillHeight:true;clip:true
                        TextArea { text:win.live.log||"Здесь появятся этапы обработки.";readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap;font.family:uiFont;font.pixelSize:14;color:win.ink.fg;background:Rectangle { radius:14;color:"#0cffffff" } }
                    }
                    RowLayout {
                        Layout.fillWidth:true;spacing:7
                        QuietButton { text:"Полный журнал ошибок";onClicked:windowBridge.openLogs() }
                        QuietButton { text:"Копировать";onClicked:windowBridge.copyLog() }
                        Item { Layout.fillWidth:true }
                        QuietButton { text:"Повторить экспорт";enabled:!!win.live.canRetry&&!win.live.busy;onClicked:windowBridge.retryExport() }
                    }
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
                        Layout.fillWidth:true;Layout.preferredHeight:178;corner:22;opticalEnabled:false
                        ColumnLayout {
                            anchors.fill:parent;anchors.margins:16;spacing:12
                            Copy { text:"Монтаж и хранение";font.pixelSize:21;font.weight:Font.DemiBold }
                            RowLayout { Layout.fillWidth:true;Copy { text:"Экспорт после монтажа";Layout.fillWidth:true }
QuietButton { text:win.autoExport?"Включено":"Выключено";selected:win.autoExport;onClicked:windowBridge.setAutoExport(!win.autoExport) } }
                            QuietButton { text:"Папки, аккаунты и обработка";Layout.preferredHeight:43;Layout.alignment:Qt.AlignLeft;enabled:!win.live.busy;onClicked:storagePopup.openSettings() }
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
                            QuietButton { objectName:"checkUpdates";text:windowBridge.updateAvailable?"Установить обновление":"Проверить обновления";prominent:true;enabled:!windowBridge.checking&&!win.live.busy&&!captionPage.dirty;onClicked:if(windowBridge.updateAvailable)windowBridge.openUpdate();else windowBridge.checkUpdates() }
                        }
                    }
                    Item { Layout.fillHeight:true }
                }
            }
        }
    }

    Rectangle {
        anchors.horizontalCenter:parent.horizontalCenter; anchors.bottom:parent.bottom; anchors.bottomMargin:20
        width:Math.min(win.width-60,toast.implicitWidth+40);height:48;radius:14;color:"#e82b2537";border.color:"#7bac90db"
        opacity:win.notice!==""?1:0;visible:opacity>0.005
        Behavior on opacity { NumberAnimation { duration:220 } }
        Copy { id:toast;anchors.centerIn:parent;text:win.notice;font.pixelSize:14 }
    }
    component SettingsPopup: Popup {
        parent:Overlay.overlay;anchors.centerIn:parent
        modal:true;focus:true;padding:20
        closePolicy:Popup.CloseOnEscape
        background:Rectangle { radius:20;color:"#272133";border.color:"#8b69b4" }
    }
    SettingsPopup {
        id:storagePopup;width:Math.min(win.width-60,680);height:Math.min(win.height-50,710)
        function openSettings() {
            if(win.live.busy)return
            let data=windowBridge.storageSettings()
            projectFolder.text=data.projects;mediaFolder.text=data.media;exportFolder.text=data.exports
            accountSettings.clear()
            for(let i=0;i<4;i++)accountSettings.append({name:data.names[i],active:data.visible[i]})
            speechModel.currentIndex=data.model==="large-v3"?1:0;vocalToggle.checked=data.vocals
            open()
        }
        ListModel { id:accountSettings }
        contentItem:ColumnLayout {
            spacing:10
            Copy { text:"Папки и аккаунты";font.pixelSize:24;font.weight:Font.DemiBold;Layout.fillWidth:true }
            ScrollView { ScrollBar.vertical:GlassScrollBar {}
                Layout.fillWidth:true;Layout.fillHeight:true;clip:true
                ColumnLayout {
                    width:storagePopup.availableWidth-12;spacing:9
                    Copy { text:"Проекты";color:win.ink.muted }
                    RowLayout { Layout.fillWidth:true
                        SearchBox { id:projectFolder;Layout.fillWidth:true;placeholderText:"Папка проектов" }
                        QuietButton { text:"Обзор";onClicked:{let p=windowBridge.chooseFolder(projectFolder.text);if(p)projectFolder.text=p} }
                    }
                    Copy { text:"Медиатека · смена папки не переносит файлы";color:win.ink.muted;font.pixelSize:13 }
                    RowLayout { Layout.fillWidth:true
                        SearchBox { id:mediaFolder;Layout.fillWidth:true;placeholderText:"По умолчанию" }
                        QuietButton { text:"Обзор";onClicked:{let p=windowBridge.chooseFolder(mediaFolder.text);if(p)mediaFolder.text=p} }
                    }
                    Copy { text:"Готовые видео";color:win.ink.muted }
                    RowLayout { Layout.fillWidth:true
                        SearchBox { id:exportFolder;Layout.fillWidth:true;placeholderText:"По умолчанию" }
                        QuietButton { text:"Обзор";onClicked:{let p=windowBridge.chooseFolder(exportFolder.text);if(p)exportFolder.text=p} }
                    }
                    Copy { text:"Аккаунты · активность на экране монтажа";font.pixelSize:16;font.weight:Font.DemiBold }
                    Repeater {
                        model:accountSettings
                        delegate:RowLayout {
                            required property int index;required property string name;required property bool active
                            Layout.fillWidth:true
                            SearchBox { text:name;maximumLength:40;Layout.fillWidth:true;onTextEdited:accountSettings.setProperty(index,"name",text) }
                            QuietButton { text:active?"Активен":"Скрыт";selected:active;onClicked:accountSettings.setProperty(index,"active",!active) }
                        }
                    }
                    RowLayout { Layout.fillWidth:true
                        Copy { text:"Распознавание";Layout.fillWidth:true }
                        ComboBox { id:speechModel;model:["medium","large-v3"] }
                        CheckBox { id:vocalToggle;text:"Отделять вокал";palette.windowText:win.ink.fg }
                    }
                    Copy { text:"Экспорт звука: AAC 320 кбит/с";font.pixelSize:13;color:win.ink.muted }
                }
            }
            RowLayout { Layout.fillWidth:true;Item { Layout.fillWidth:true }
                QuietButton { text:"Отмена";onClicked:storagePopup.close() }
                QuietButton { text:"Сохранить";prominent:true;enabled:!win.live.busy;onClicked:{
                    let names=[],visible=[]
                    for(let i=0;i<accountSettings.count;i++){names.push(accountSettings.get(i).name);visible.push(accountSettings.get(i).active)}
                    if(windowBridge.saveStorage({projects:projectFolder.text,media:mediaFolder.text,exports:exportFolder.text,names:names,visible:visible,model:speechModel.currentText,vocals:vocalToggle.checked}))storagePopup.close()
                } }
            }
        }
    }
    SettingsPopup {
        id:telegramPopup;width:Math.min(win.width-60,570);height:450
        function openSettings() {
            if(win.live.busy)return
            let data=windowBridge.telegramSettings()
            telegramToken.text="";telegramToken.placeholderText=data.configured?"Токен сохранён · оставить пустым":"Токен BotFather"
            telegramChats.text=data.chats;open()
        }
        onClosed:telegramToken.text=""
        contentItem:ColumnLayout {
            spacing:12
            Copy { text:"Подключение Telegram";font.pixelSize:24;font.weight:Font.DemiBold;Layout.fillWidth:true }
            SearchBox { id:telegramToken;Layout.fillWidth:true;echoMode:TextInput.Password;placeholderText:"Токен BotFather" }
            SearchBox { id:telegramChats;Layout.fillWidth:true;placeholderText:"Chat ID через запятую" }
            Copy { text:"Добавь бота в нужный чат и отправь /start.";font.pixelSize:13;color:win.ink.muted;Layout.fillWidth:true;wrapMode:Text.WordWrap }
            QuietButton { text:"Найти чаты";enabled:!win.live.busy;onClicked:windowBridge.findTelegram(telegramToken.text) }
            ScrollView { ScrollBar.vertical:GlassScrollBar {} Layout.fillWidth:true;Layout.fillHeight:true;clip:true
                TextArea { text:win.live.telegramFound||"";readOnly:true;selectByMouse:true;color:win.ink.fg;wrapMode:TextEdit.Wrap;background:Rectangle { radius:12;color:"#12ffffff" } }
            }
            Copy { text:win.live.telegramStatus||"";font.pixelSize:13;color:win.ink.muted;Layout.fillWidth:true;wrapMode:Text.WordWrap }
            RowLayout { Layout.fillWidth:true;Item { Layout.fillWidth:true }
                QuietButton { text:"Закрыть";onClicked:telegramPopup.close() }
                QuietButton { text:"Сохранить";prominent:true;enabled:!win.live.busy;onClicked:if(windowBridge.saveTelegram(telegramToken.text,telegramChats.text))telegramPopup.close() }
            }
        }
    }
    SettingsPopup {
        id:manualVideoPopup;width:Math.min(win.width-60,560);height:330
        property string path:""
        onOpened:{path="";manualSong.text="";manualAccount.currentIndex=-1}
        contentItem:ColumnLayout {
            spacing:12
            Copy { text:"Отправить отдельный MP4";font.pixelSize:22;font.weight:Font.DemiBold;Layout.fillWidth:true }
            RowLayout { Layout.fillWidth:true
                Copy { text:manualVideoPopup.path||"Файл не выбран";Layout.fillWidth:true;font.pixelSize:14 }
                QuietButton { text:"Выбрать";enabled:!win.live.busy;onClicked:{let data=windowBridge.pickManualVideo();if(data.path){manualVideoPopup.path=data.path;manualSong.text=data.song;manualAccount.currentIndex=data.account}} }
            }
            SearchBox { id:manualSong;Layout.fillWidth:true;placeholderText:"Название песни";maximumLength:180 }
            ComboBox { id:manualAccount;Layout.fillWidth:true;model:win.live.accounts||[];currentIndex:-1 }
            Copy { text:win.live.telegramStatus||"";Layout.fillWidth:true;font.pixelSize:13;color:win.ink.muted;wrapMode:Text.WordWrap }
            Item { Layout.fillHeight:true }
            RowLayout { Layout.fillWidth:true;Item { Layout.fillWidth:true }
                QuietButton { text:"Закрыть";onClicked:manualVideoPopup.close() }
                QuietButton { text:"Отправить";prominent:true;enabled:!!manualVideoPopup.path&&manualAccount.currentIndex>=0&&!win.live.busy;onClicked:windowBridge.sendManualVideo(manualVideoPopup.path,manualAccount.currentIndex,manualSong.text) }
            }
        }
    }
    SettingsPopup {
        id:lyricsPopup;width:Math.min(win.width-60,600);height:440
        onOpened:lyricsInput.text=""
        contentItem:ColumnLayout {
            spacing:12
            Copy { text:"Текст песни";font.pixelSize:24;font.weight:Font.DemiBold }
            Copy { text:"Одна фраза на строку. Расстановка будет черновой — проверь тайминги.";font.pixelSize:13;color:win.ink.muted;Layout.fillWidth:true;wrapMode:Text.WordWrap }
            ScrollView { ScrollBar.vertical:GlassScrollBar {} Layout.fillWidth:true;Layout.fillHeight:true;clip:true
                TextArea { id:lyricsInput;color:win.ink.fg;wrapMode:TextEdit.Wrap;placeholderText:"Вставь текст песни";background:Rectangle { radius:12;color:"#12ffffff" } }
            }
            RowLayout { Layout.fillWidth:true;Item { Layout.fillWidth:true }
                QuietButton { text:"Отмена";onClicked:lyricsPopup.close() }
                QuietButton { text:"Распределить";prominent:true;enabled:lyricsInput.text.trim().length>0&&!win.live.busy&&!captionPage.dirty;onClicked:{let data=windowBridge.draftCaptions(captionPage.songKey,lyricsInput.text);if(data.rows){captionPage.applyDraft(data);lyricsPopup.close()}} }
            }
        }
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
