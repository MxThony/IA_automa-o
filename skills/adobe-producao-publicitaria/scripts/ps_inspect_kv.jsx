// ps_inspect_kv.jsx
// Inspeciona o documento aberto no Adobe Photoshop (PT-BR ou EN) e retorna JSON com metadados e arvore de camadas.
#target photoshop

(function () {
  if (app.documents.length === 0) {
    return '{"error":"Nenhum documento aberto no Photoshop."}';
  }

  var prevUnits = app.preferences.rulerUnits;
  app.preferences.rulerUnits = Units.PIXELS;

  function esc(str) {
    return String(str)
      .replace(/\\/g, "\\\\")
      .replace(/"/g, '\\"')
      .replace(/\r/g, "\\r")
      .replace(/\n/g, "\\n")
      .replace(/\t/g, "\\t");
  }

  function inspectLayer(layer) {
    var isGroup = (layer.typename === "LayerSet");
    var bounds = [];
    try {
      for (var b = 0; b < 4; b++) {
        bounds.push(Math.round(layer.bounds[b].as("px")));
      }
    } catch (e) {}

    var parts = [
      '"name":"' + esc(layer.name) + '"',
      '"type":"' + (isGroup ? "group" : String(layer.kind)) + '"',
      '"visible":' + (layer.visible ? "true" : "false"),
      '"isBackground":' + ((!isGroup && layer.isBackgroundLayer) ? "true" : "false"),
      '"boundsPx":[' + bounds.join(",") + ']'
    ];

    if (!isGroup && layer.kind === LayerKind.TEXT) {
      try {
        var ti = layer.textItem;
        parts.push('"text":"' + esc(ti.contents) + '"');
        try { parts.push('"font":"' + esc(ti.font) + '"'); } catch (e1) {}
        try { parts.push('"fontSizePt":' + Number(ti.size.as("pt")).toFixed(1)); } catch (e2) {}
      } catch (e) {}
    }

    if (isGroup) {
      var children = [];
      for (var i = 0; i < layer.layers.length; i++) {
        children.push(inspectLayer(layer.layers[i]));
      }
      parts.push('"children":[' + children.join(",") + ']');
    }

    return "{" + parts.join(",") + "}";
  }

  var doc = app.activeDocument;
  var layersJson = [];
  for (var i = 0; i < doc.layers.length; i++) {
    layersJson.push(inspectLayer(doc.layers[i]));
  }

  var result = "{" +
    '"document":"' + esc(doc.name) + '",' +
    '"widthPx":' + Math.round(doc.width.as("px")) + ',' +
    '"heightPx":' + Math.round(doc.height.as("px")) + ',' +
    '"resolutionDpi":' + doc.resolution + ',' +
    '"colorMode":"' + esc(String(doc.mode)) + '",' +
    '"layers":[' + layersJson.join(",") + ']' +
  "}";

  app.preferences.rulerUnits = prevUnits;
  return result;
})();
