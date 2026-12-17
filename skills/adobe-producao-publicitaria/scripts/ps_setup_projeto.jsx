// ps_setup_projeto.jsx
// Cria um novo projeto no Adobe Photoshop 2027 exatamente no padrao do estudio:
// - 150 Pixels/centimetro (ppcm), Cores RGB 8 bit, sRGB IEC61966-2.1, Pixels Quadrados, fundo Branco
// - Pranchetas nomeadas em minusculo: feed-1..N, story-1..N (obrigatorio p/ todo feed) e carrossel-C-S
// - Arvore de pastas coloridas em cada prancheta: logo (vermelho), text/information/title/paragraph (laranja), imgs/effect (amarelo), background (verde-agua)
// - Novo layout de guia: 3x3 colunas/linhas, margem 90 px nos 4 lados, cor vermelha (#FF0000)
//
// Variaveis de ambiente opcionais (via osascript/shell antes de chamar):
//   PS_PROJECT_NAME   (padrao: "nome do projeto")
//   PS_FEEDS          (padrao: "1" -> cria feed-1 + story-1)
//   PS_CARROSSEIS     (padrao: "3,2" -> linha 1 com 3 slides, linha 2 com 2 slides; "" para nenhum)

#target photoshop

(function () {
  var prevUnits = app.preferences.rulerUnits;
  app.preferences.rulerUnits = Units.PIXELS;

  var projectName = $.getenv("PS_PROJECT_NAME") || "nome do projeto";
  var feedCount = parseInt($.getenv("PS_FEEDS") || "1", 10);
  if (isNaN(feedCount) || feedCount < 0) feedCount = 1;

  var carrosselSpec = $.getenv("PS_CARROSSEIS");
  if (carrosselSpec === null) carrosselSpec = "3,2";
  var carrosseis = [];
  if (carrosselSpec.replace(/\s+/g, "") !== "") {
    var parts = carrosselSpec.split(",");
    for (var p = 0; p < parts.length; p++) {
      var n = parseInt(parts[p], 10);
      if (!isNaN(n) && n > 0) carrosseis.push(n);
    }
  }

  // 150 ppcm = 150 * 2.54 = 381 ppi (Document.add usa pixels/polegada internamente)
  var ppiFor150ppcm = 381;

  var doc = app.documents.add(
    UnitValue(1080, "px"),
    UnitValue(1350, "px"),
    ppiFor150ppcm,
    projectName,
    NewDocumentMode.RGB,
    DocumentFill.WHITE,
    1.0,
    BitsPerChannelType.EIGHT,
    "sRGB IEC61966-2.1"
  );

  // Action Manager helpers
  function cTID(s) { return app.charIDToTypeID(s); }
  function sTID(s) { return app.stringIDToTypeID(s); }

  function setLayerColor(colorId, stringColorId) {
    // Valores validos: "Rd  " (red), "Orng" (orange), "Ylw " (yellow), "seafoam" (verde-agua, fallback "Grn "), "Bl  " (blue)
    function applyColor(typeId) {
      var desc = new ActionDescriptor();
      var ref = new ActionReference();
      ref.putEnumerated(cTID("Lyr "), cTID("Ordn"), cTID("Trgt"));
      desc.putReference(cTID("null"), ref);
      var colorDesc = new ActionDescriptor();
      colorDesc.putEnumerated(cTID("Clr "), cTID("Clr "), typeId);
      desc.putObject(cTID("T   "), cTID("Lyr "), colorDesc);
      executeAction(cTID("setd"), desc, DialogModes.NO);
    }
    if (stringColorId) {
      try {
        applyColor(sTID(stringColorId));
        return;
      } catch (e) {}
    }
    try { applyColor(cTID(colorId)); } catch (e) {}
  }

  function createArtboard(name, left, top, width, height) {
    var desc = new ActionDescriptor();
    var ref = new ActionReference();
    ref.putClass(sTID("artboardSection"));
    desc.putReference(cTID("null"), ref);
    desc.putInteger(sTID("layerSectionStart"), 0);
    desc.putInteger(sTID("layerSectionEnd"), 0);
    desc.putString(cTID("Nm  "), name);

    var abDesc = new ActionDescriptor();
    var rectDesc = new ActionDescriptor();
    rectDesc.putDouble(cTID("Top "), top);
    rectDesc.putDouble(cTID("Left"), left);
    rectDesc.putDouble(cTID("Btom"), top + height);
    rectDesc.putDouble(cTID("Rght"), left + width);
    abDesc.putObject(sTID("artboardRect"), sTID("classFloatRect"), rectDesc);
    abDesc.putInteger(sTID("artboardBackgroundType"), 1); // branco

    desc.putObject(sTID("artboard"), sTID("artboard"), abDesc);
    executeAction(cTID("Mk  "), desc, DialogModes.NO);
    var abLayer = doc.activeLayer;
    abLayer.name = name;
    return abLayer;
  }

  function addColoredGroup(parentGroup, name, colorId, stringColorId) {
    var g = parentGroup.layerSets.add();
    g.name = name;
    doc.activeLayer = g;
    setLayerColor(colorId, stringColorId);
    return g;
  }

  function populateStudioFolders(artboardGroup) {
    // Criacao de baixo para cima para garantir ordem final (topo -> base):
    // logo (Vermelho) > text [information, title, paragraph] (Laranja) > imgs [effect] (Amarelo) > background (Verde-agua)
    addColoredGroup(artboardGroup, "background", "Grn ", "seafoam");

    var imgsGroup = addColoredGroup(artboardGroup, "imgs", "Ylw ");
    addColoredGroup(imgsGroup, "effect", "Ylw ");

    var textGroup = addColoredGroup(artboardGroup, "text", "Orng");
    addColoredGroup(textGroup, "paragraph", "Orng");
    addColoredGroup(textGroup, "title", "Orng");
    addColoredGroup(textGroup, "information", "Orng");

    addColoredGroup(artboardGroup, "logo", "Rd  ");
  }

  function clearExistingGuides() {
    try {
      executeAction(sTID("clearAllGuides"), new ActionDescriptor(), DialogModes.NO);
    } catch (e) {}
  }

  function setGuideColorRed() {
    // Define cor personalizada das guias para vermelho (#FF0000) nas preferencias do Photoshop
    try {
      var desc = new ActionDescriptor();
      var ref = new ActionReference();
      ref.putProperty(cTID("Prpr"), cTID("GdPr"));
      ref.putEnumerated(cTID("capp"), cTID("Ordn"), cTID("Trgt"));
      desc.putReference(cTID("null"), ref);
      var gdDesc = new ActionDescriptor();
      gdDesc.putEnumerated(cTID("GdsC"), cTID("GdCl"), cTID("Cstm"));
      var rgbDesc = new ActionDescriptor();
      rgbDesc.putDouble(cTID("Rd  "), 255.0);
      rgbDesc.putDouble(cTID("Grn "), 0.0);
      rgbDesc.putDouble(cTID("Bl  "), 0.0);
      gdDesc.putObject(cTID("GdCC"), cTID("RGBC"), rgbDesc);
      desc.putObject(cTID("T   "), cTID("GdPr"), gdDesc);
      executeAction(cTID("setd"), desc, DialogModes.NO);
    } catch (e) {}
  }

  function addGuide(positionPx, orientationChar) {
    // orientationChar: "Vrtc" ou "Hrzn"
    var desc = new ActionDescriptor();
    var guideDesc = new ActionDescriptor();
    guideDesc.putUnitDouble(cTID("Pstn"), cTID("#Pxl"), positionPx);
    guideDesc.putEnumerated(cTID("Ornt"), cTID("Ornt"), cTID(orientationChar));
    desc.putObject(cTID("Nw  "), cTID("Gd  "), guideDesc);
    executeAction(cTID("Mk  "), desc, DialogModes.NO);
  }

  function addGridGuides(left, top, width, height, margin, cols, rows) {
    // Margens externas (90 px nos 4 lados)
    addGuide(left + margin, "Vrtc");
    addGuide(left + width - margin, "Vrtc");
    addGuide(top + margin, "Hrzn");
    addGuide(top + height - margin, "Hrzn");

    var innerW = width - margin * 2;
    var innerH = height - margin * 2;
    for (var c = 1; c < cols; c++) {
      addGuide(left + margin + (innerW * c / cols), "Vrtc");
    }
    for (var r = 1; r < rows; r++) {
      addGuide(top + margin + (innerH * r / rows), "Hrzn");
    }
  }

  // Limpa guias existentes e aplica cor vermelha (#FF0000) nas guias
  clearExistingGuides();
  setGuideColorRed();

  // Guarda referencia da camada de fundo inicial para remover depois das pranchetas
  var initialLayer = doc.activeLayer;

  var gapBetweenGroups = 100;
  var curX = 0;
  var createdArtboards = [];

  // 1) Pares obrigatorios feed-N + story-N
  for (var f = 1; f <= feedCount; f++) {
    var abFeed = createArtboard("feed-" + f, curX, 0, 1080, 1350);
    populateStudioFolders(abFeed);
    addGridGuides(curX, 0, 1080, 1350, 90, 3, 3);
    createdArtboards.push("feed-" + f);
    curX += 1080 + gapBetweenGroups;

    var abStory = createArtboard("story-" + f, curX, 0, 1080, 1920);
    populateStudioFolders(abStory);
    addGridGuides(curX, 0, 1080, 1920, 90, 3, 3);
    createdArtboards.push("story-" + f);
    curX += 1080 + gapBetweenGroups;
  }

  // 2) Carrosseis (uma linha horizontal por carrossel, slides colados lado a lado)
  var carrosselStartX = curX;
  var rowY = 0;
  for (var ci = 0; ci < carrosseis.length; ci++) {
    var slideCount = carrosseis[ci];
    var cx = carrosselStartX;
    for (var s = 1; s <= slideCount; s++) {
      var abName = "carrossel-" + (ci + 1) + "-" + s;
      var abSlide = createArtboard(abName, cx, rowY, 1080, 1350);
      populateStudioFolders(abSlide);
      addGridGuides(cx, rowY, 1080, 1350, 90, 3, 3);
      createdArtboards.push(abName);
      cx += 1080; // slides encostados para continuidade visual
    }
    rowY += 1350 + 120;
  }

  // Remove camada inicial vazia fora das pranchetas
  try {
    if (doc.layers.length > createdArtboards.length) {
      initialLayer.remove();
    }
  } catch (e) {}

  app.preferences.rulerUnits = prevUnits;
  return '{"ok":true,"project":"' + projectName + '","resolution":"150ppcm","artboards":' + createdArtboards.length + '}';
})();
