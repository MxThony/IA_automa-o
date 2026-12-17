// ai_inspect_doc.jsx
// Inspeciona o documento aberto no Adobe Illustrator e retorna JSON com artboards, camadas e textos editaveis.
#target illustrator

(function () {
  if (app.documents.length === 0) {
    return '{"error":"Nenhum documento aberto no Illustrator."}';
  }

  function esc(str) {
    return String(str)
      .replace(/\\/g, "\\\\")
      .replace(/"/g, '\\"')
      .replace(/\r/g, "\\r")
      .replace(/\n/g, "\\n")
      .replace(/\t/g, "\\t");
  }

  var doc = app.activeDocument;

  var artboardsJson = [];
  for (var a = 0; a < doc.artboards.length; a++) {
    var ab = doc.artboards[a];
    var rect = ab.artboardRect; // [left, top, right, bottom] em pt
    var w = Math.round(rect[2] - rect[0]);
    var h = Math.round(rect[1] - rect[3]);
    artboardsJson.push(
      '{"index":' + a + ',"name":"' + esc(ab.name) + '","widthPt":' + w + ',"heightPt":' + h + '}'
    );
  }

  var layersJson = [];
  for (var i = 0; i < doc.layers.length; i++) {
    var ly = doc.layers[i];
    layersJson.push(
      '{"name":"' + esc(ly.name) + '","visible":' + (ly.visible ? "true" : "false") +
      ',"locked":' + (ly.locked ? "true" : "false") +
      ',"textFrames":' + ly.textFrames.length +
      ',"placedItems":' + ly.placedItems.length + '}'
    );
  }

  var textsJson = [];
  var maxTexts = Math.min(doc.textFrames.length, 60);
  for (var t = 0; t < maxTexts; t++) {
    var tf = doc.textFrames[t];
    var fontName = "";
    try { fontName = tf.textRange.characterAttributes.textFont.name; } catch (e) {}
    textsJson.push(
      '{"name":"' + esc(tf.name) + '","layer":"' + esc(tf.layer.name) +
      '","font":"' + esc(fontName) + '","contents":"' + esc(tf.contents) + '"}'
    );
  }

  return "{" +
    '"document":"' + esc(doc.name) + '",' +
    '"colorSpace":"' + esc(String(doc.documentColorSpace)) + '",' +
    '"artboards":[' + artboardsJson.join(",") + '],' +
    '"layers":[' + layersJson.join(",") + '],' +
    '"textFrames":[' + textsJson.join(",") + ']' +
  "}";
})();
