// ps_batch_from_csv.jsx
// Producao em lote no Photoshop: le um CSV (peca_id;TITULO;SUBTITULO;CTA;...)
// substitui camadas de texto pelo nome exato mantendo estilo/fonte e exporta PNGs sem alterar o KV original.
// Configure os caminhos via variaveis de ambiente ou edite CONFIG abaixo antes de rodar.
#target photoshop

(function () {
  if (app.documents.length === 0) {
    return '{"error":"Abra o KV mestre (.psd) no Photoshop antes de rodar o lote."}';
  }

  var csvPath = $.getenv("ADOBE_BATCH_CSV") || "";
  var outDirPath = $.getenv("ADOBE_BATCH_OUT") || "";

  if (!csvPath || !outDirPath) {
    return '{"error":"Defina ADOBE_BATCH_CSV e ADOBE_BATCH_OUT antes de executar."}';
  }

  var csvFile = new File(csvPath);
  if (!csvFile.exists) {
    return '{"error":"Arquivo CSV nao encontrado: ' + csvPath + '"}';
  }

  var outFolder = new Folder(outDirPath);
  if (!outFolder.exists) outFolder.create();

  csvFile.encoding = "UTF-8";
  csvFile.open("r");
  var raw = csvFile.read();
  csvFile.close();

  var lines = raw.replace(/\r\n/g, "\n").replace(/\r/g, "\n").split("\n");
  if (lines.length < 2) {
    return '{"error":"CSV precisa de cabecalho + ao menos 1 linha de peca."}';
  }

  var sep = (lines[0].indexOf(";") !== -1) ? ";" : ",";
  var headers = lines[0].split(sep);

  function findLayerByName(container, targetName) {
    for (var i = 0; i < container.layers.length; i++) {
      var l = container.layers[i];
      if (l.name === targetName) return l;
      if (l.typename === "LayerSet") {
        var found = findLayerByName(l, targetName);
        if (found) return found;
      }
    }
    return null;
  }

  function hideGuidesIfPresent(container) {
    var names = ["SAFE_AREA", "GUIAS", "GUIDES"];
    for (var i = 0; i < names.length; i++) {
      var l = findLayerByName(container, names[i]);
      if (l) l.visible = false;
    }
  }

  var masterDoc = app.activeDocument;
  var exported = [];

  for (var r = 1; r < lines.length; r++) {
    var line = lines[r];
    if (!line || line.replace(/\s+/g, "") === "") continue;
    var cols = line.split(sep);
    var workDoc = masterDoc.duplicate("batch_" + r, false);
    app.activeDocument = workDoc;

    hideGuidesIfPresent(workDoc);

    var pecaId = "peca_" + r;
    for (var c = 0; c < headers.length; c++) {
      var key = headers[c].replace(/^\s+|\s+$/g, "");
      var val = (cols[c] || "").replace(/^\s+|\s+$/g, "").replace(/\\n/g, "\r");
      if (key === "peca_id" && val) {
        pecaId = val;
        continue;
      }
      if (!key || !val) continue;
      var targetLayer = findLayerByName(workDoc, key);
      if (targetLayer && targetLayer.typename === "ArtLayer" && targetLayer.kind === LayerKind.TEXT) {
        targetLayer.textItem.contents = val;
      }
    }

    var outFile = new File(outFolder.fsName + "/" + pecaId + ".png");
    var opts = new ExportOptionsSaveForWeb();
    opts.format = SaveDocumentType.PNG;
    opts.PNG8 = false;
    opts.transparency = true;
    opts.quality = 100;
    workDoc.exportDocument(outFile, ExportType.SAVEFORWEB, opts);
    exported.push(outFile.fsName);

    workDoc.close(SaveOptions.DONOTSAVECHANGES);
  }

  app.activeDocument = masterDoc;
  return '{"ok":true,"exportedCount":' + exported.length + '}';
})();
