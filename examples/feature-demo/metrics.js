const coreSourceFiles = [
  "../../core/src/index.js",
  "../../core/src/RouterCore.js",
  "../../core/src/ShellState.js",
  "../../core/src/DialogService.js",
  "../../core/src/ModalController.js",
  "../../core/src/DialogDragController.js",
  "../../core/src/DialogAnchor.js",
  "../../core/src/RouteHotkeys.js",
  "../../core/src/FilePicker.js",
  "../../core/src/SplitPane.js"
];

const coreCssFiles = [
  "../../core/css/base.css",
  "../../core/css/shell.css",
  "../../core/css/preset-classic.css",
  "../../core/css/preset-modern.css",
  "../../core/css/preset-dark.css"
];

export async function refreshCoreMetrics() {
  for (const [type, files] of [["js", coreSourceFiles], ["css", coreCssFiles]]) {
    document.querySelector(`[data-scope="${type}"]`).textContent = files.map(path => path.split("/").pop()).join(", ");
  }
  const jsFilesNode = document.querySelector('[data-metric="js-files"]');
  const cssFilesNode = document.querySelector('[data-metric="css-files"]');
  const jsLinesNode = document.querySelector('[data-metric="js-lines"]');
  const cssLinesNode = document.querySelector('[data-metric="css-lines"]');
  const viewerJSNode = document.querySelector('[data-metric="viewer-js"]');
  const viewerCSSNode = document.querySelector('[data-metric="viewer-css"]');

  if (!jsFilesNode || !cssFilesNode || !jsLinesNode || !cssLinesNode) return;

  jsFilesNode.textContent = String(coreSourceFiles.length);
  cssFilesNode.textContent = String(coreCssFiles.length);
  jsLinesNode.textContent = "...";
  cssLinesNode.textContent = "...";

  try {
    const [jsLines, cssLines, viewerJS, viewerCSS] = await Promise.all([
      readTotalNonEmptyLines(coreSourceFiles),
      readTotalNonEmptyLines(coreCssFiles),
      readTotalNonEmptyLines(["../../file-viewer/index.js", "../../file-viewer/pdf.js"]),
      readNonEmptyLineCount("../../file-viewer/style.css")
    ]);

    jsLinesNode.textContent = String(jsLines);
    cssLinesNode.textContent = String(cssLines);
    viewerJSNode.textContent = viewerJS;
    viewerCSSNode.textContent = viewerCSS;
  } catch (error) {
    jsLinesNode.textContent = "n/a";
    cssLinesNode.textContent = "n/a";
    viewerJSNode.textContent = viewerCSSNode.textContent = "n/a";
    console.error("Failed to recalculate core metrics", error);
  }
}

async function readTotalNonEmptyLines(paths) {
  const counts = await Promise.all(paths.map(readNonEmptyLineCount));
  return counts.reduce((sum, count) => sum + count, 0);
}

async function readNonEmptyLineCount(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`Failed to load ${path}: ${response.status}`);

  const text = await response.text();
  return text.split(/\r?\n/).filter((line) => line.trim().length > 0).length;
}
