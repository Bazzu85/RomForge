const macroDefinitions = {
  unzip: { icon: "⇩", title: { en: "Extract ZIP files", it: "Estrai file ZIP" }, description: { en: "Extract archives into the target folder or into a folder named after each archive.", it: "Estrai gli archivi nella cartella scelta o in una sottocartella con il nome dell'archivio." } },
  zip_files: { icon: "⇧", title: { en: "Create ZIP archives", it: "Crea archivi ZIP" }, description: { en: "Create one archive per game folder, including its files, or group all files into one archive.", it: "Crea un archivio per ogni cartella gioco, includendo i file contenuti, oppure raggruppa tutti i file in un unico archivio." } },
  group_to_subfolders: { icon: "▦", title: { en: "Group files and folders", it: "Raggruppa file e cartelle" }, description: { en: "Match file or folder names with a wildcard, regular expression, or delimiter and group them.", it: "Raggruppa file o cartelle in base a un carattere jolly, un'espressione regolare o un delimitatore." } },
  flatten_subfolders: { icon: "↟", title: { en: "Flatten subfolders", it: "Sposta file nella cartella principale" }, description: { en: "Move files from nested folders into the selected folder and optionally remove empty folders.", it: "Sposta i file dalle sottocartelle nella cartella selezionata e, facoltativamente, elimina quelle vuote." } },
  create_m3u: { icon: "≡", title: { en: "Create M3U playlists", it: "Crea playlist M3U" }, description: { en: "Create a playlist in game folders containing files with the selected extension.", it: "Crea playlist nelle cartelle dei giochi con file dell'estensione selezionata." } }
};

const translations = {
  en: {
    workspace: "LOCAL WORKSPACE", heroTitle: "Your ROM library, organized.", heroSubtitle: "Preview your collection, then run safe, repeatable actions.",
    targetFolder: "Target folder", folderHint: "Choose a ROM folder to inspect its contents.", recentFolders: "Recent folders", browse: "Browse", inspect: "Inspect",
    exclusionTitle: "Scan exclusions", exclusionLabel: "One glob pattern per line", exclusionHint: "Patterns apply to folder preview and all actions. Names match at any depth; use **/Folder/** for paths.",
    exclusionPlaceholder: ".DS_Store\nThumbs.db\ncache\n*.tmp", saveExclusions: "Save exclusions", exclusionsSaved: "Exclusions saved and applied.",
    logSettings: "Logging", logLevel: "Log level", logHint: "Daily log files are saved in logs/ beside the application.",
    logLevelSaved: "Log level saved.", logDebug: "DEBUG", logInfo: "INFO", logWarning: "WARNING", logError: "ERROR", logCritical: "CRITICAL",
    contents: "Folder contents", extensions: "Extensions", extensionHint: "Files found across this folder", toolbox: "TOOLBOX", actionsTitle: "Choose an action",
    actionNavigationHint: "Choose an action and work here; use Home to return", openAction: "Open action →", backHome: "← Home", macroAction: "MACRO ACTION",
    savedTemplate: "Saved template", chooseTemplate: "Choose a template", templateName: "Template name", saveTemplate: "Save template",
    parameters: "Parameters", parametersHint: "Adjust the operation before previewing it.", useAlternateDestination: "Use a different destination folder", destinationFolder: "Destination folder", destinationFolderHint: "The source remains the selected ROM folder. A missing destination folder will be created when you run the action.", destinationPlaceholder: "e.g. H:\\ROM output", destinationRequired: "Choose a destination folder or turn off the alternate destination option.", conflictHandling: "Name conflicts",
    skipConflicts: "Skip existing", renameConflicts: "Add a number", overwriteConflicts: "Overwrite",
    dryRun: "Dry Run", run: "Run", previewResults: "Preview results", localOnly: "RomForge runs locally. Your ROM files are never uploaded.",
    noFolder: "Choose a target folder on the home page first.", noFolderContents: "This folder is empty.", noExtensions: "No files found.",
    entryFolder: "folder", entryZip: "archive", entryFile: "file", create: "create", overwrite: "overwrite", rename: "rename",
    folderCount: (count) => `${count} top-level item${count === 1 ? "" : "s"}`, templateSaved: "Template saved.", enterTemplateName: "Enter a template name.",
    previewDone: "Dry run complete — no files were changed.", runDone: "Operation finished.", completed: "completed", planned: "planned",
    loadingScan: "Scanning the target folder…", loadingAction: "Processing files…", cancelOperation: "Cancel", cancelling: "Cancelling…",
    cancelled: "Operation cancelled.", cancelledBadge: "Cancelled", workingOn: "Working on",
    refreshFailed: "The operation finished, but the folder could not be refreshed.",
    operations: "Operations", ignored: "Ignored", conflicts: "Conflicts", generated: "Generated", failures: "Failures",
    from: "Source", to: "Destination", status: "Status", none: "None", actionError: "Unable to complete the request.",
    unzipDestination: "Extract to", targetRoot: "Target folder", archiveFolder: "Archive-named subfolder",
    deleteArchiveAfterExtract: "Delete ZIP after successful extraction",
    archivesToDelete: "ZIP archives to delete after successful extraction", deletedArchives: "Deleted ZIP archives",
    itemsToProcess: "Items to process", allItems: "All items", allFilesScope: "All files", allFoldersScope: "All folders", selectedFiles: "Selected files", selectedFolders: "Selected folders",
    filterItems: "Filter files and folders", selectionHint: "Folder selection includes matching items recursively.",
    selectionItemFolder: "Folder", selectionItemArchive: "ZIP", selectionItemFile: "File",
    noSelectionItems: "No selectable items found.", selectionLoadError: "Unable to load selectable items.",
    loadingSelection: "Loading selectable items…",
    archiveMode: "Archive mode", eachFile: "One ZIP per folder", allFiles: "One ZIP for all files", archiveName: "Archive name",
    keepOriginals: "Keep original files", patternMode: "Pattern type", wildcard: "Wildcard", regularExpression: "Regular expression", delimiter: "Delimiter",
    pattern: "Pattern", patternHelp: "Example:  (Disc *) groups Disc 1 and Disc 2 folders and moves their files into one game folder.", removeEmpty: "Remove empty subfolders",
    fileExtension: "File extension", multipleOnly: "Only create playlists when there are multiple matching files",
    noMatching: "No matching operations found.", browsing: "Select a folder in the dialog.", errorFolder: "Select a valid target folder.",
    missingFolder: "Target folder unavailable"
  },
  it: {
    workspace: "AREA DI LAVORO LOCALE", heroTitle: "La tua raccolta ROM, in ordine.", heroSubtitle: "Esamina la raccolta ed esegui operazioni sicure e ripetibili.",
    targetFolder: "Cartella di destinazione", folderHint: "Scegli una cartella ROM per visualizzarne il contenuto.", recentFolders: "Cartelle recenti", browse: "Sfoglia", inspect: "Esamina",
    exclusionTitle: "Esclusioni scansione", exclusionLabel: "Un pattern glob per riga", exclusionHint: "I pattern si applicano all’anteprima e a tutte le azioni. I nomi valgono a ogni livello; usa **/Cartella/** per i percorsi.",
    exclusionPlaceholder: ".DS_Store\nThumbs.db\ncache\n*.tmp", saveExclusions: "Salva esclusioni", exclusionsSaved: "Esclusioni salvate e applicate.",
    logSettings: "Log", logLevel: "Livello di log", logHint: "I log giornalieri sono salvati in logs/ accanto all’applicazione.",
    logLevelSaved: "Livello di log salvato.", logDebug: "DEBUG", logInfo: "INFO", logWarning: "WARNING", logError: "ERROR", logCritical: "CRITICAL",
    contents: "Contenuto cartella", extensions: "Estensioni", extensionHint: "File trovati nella cartella", toolbox: "STRUMENTI", actionsTitle: "Scegli un'azione",
    actionNavigationHint: "Scegli un’azione e lavora qui; usa Home per tornare", openAction: "Apri azione →", backHome: "← Home", macroAction: "AZIONE MACRO",
    savedTemplate: "Template salvato", chooseTemplate: "Scegli un template", templateName: "Nome template", saveTemplate: "Salva template",
    parameters: "Parametri", parametersHint: "Imposta i parametri prima di visualizzare l'anteprima.", useAlternateDestination: "Usa una cartella di destinazione diversa", destinationFolder: "Cartella di destinazione", destinationFolderHint: "La cartella ROM selezionata resta l'origine. Se la destinazione non esiste, verrà creata all'avvio dell'operazione.", destinationPlaceholder: "es. H:\\ROM di destinazione", destinationRequired: "Scegli una cartella di destinazione o disattiva l'opzione di destinazione alternativa.", conflictHandling: "Conflitti di nome",
    skipConflicts: "Ignora esistenti", renameConflicts: "Aggiungi un numero", overwriteConflicts: "Sovrascrivi",
    dryRun: "Simulazione", run: "Esegui", previewResults: "Risultati anteprima", localOnly: "RomForge funziona in locale. I file ROM non vengono caricati.",
    noFolder: "Scegli prima una cartella nella pagina iniziale.", noFolderContents: "La cartella è vuota.", noExtensions: "Nessun file trovato.",
    entryFolder: "cartella", entryZip: "archivio", entryFile: "file", create: "creazione", overwrite: "sovrascrittura", rename: "rinomina",
    folderCount: (count) => `${count} elementi nella cartella principale`, templateSaved: "Template salvato.", enterTemplateName: "Inserisci il nome del template.",
    previewDone: "Simulazione completata: nessun file è stato modificato.", runDone: "Operazione completata.", completed: "completate", planned: "previste",
    loadingScan: "Analisi della cartella in corso…", loadingAction: "Elaborazione dei file…", cancelOperation: "Annulla", cancelling: "Annullamento…",
    cancelled: "Operazione annullata.", cancelledBadge: "Annullata", workingOn: "Elemento in elaborazione",
    refreshFailed: "Operazione completata, ma non è stato possibile aggiornare la cartella.",
    operations: "Operazioni", ignored: "Ignorati", conflicts: "Conflitti", generated: "Generati", failures: "Errori",
    from: "Origine", to: "Destinazione", status: "Stato", none: "Nessuno", actionError: "Impossibile completare la richiesta.",
    unzipDestination: "Estrai in", targetRoot: "Cartella principale", archiveFolder: "Sottocartella con nome archivio",
    deleteArchiveAfterExtract: "Elimina lo ZIP dopo l’estrazione completata",
    archivesToDelete: "Archivi ZIP da eliminare dopo l’estrazione", deletedArchives: "Archivi ZIP eliminati",
    itemsToProcess: "Elementi da elaborare", allItems: "Tutti gli elementi", allFilesScope: "Tutti i file", allFoldersScope: "Tutte le cartelle", selectedFiles: "File selezionati", selectedFolders: "Directory selezionate",
    filterItems: "Filtra file e cartelle", selectionHint: "Selezionando una directory vengono inclusi ricorsivamente gli elementi compatibili.",
    selectionItemFolder: "Cartella", selectionItemArchive: "ZIP", selectionItemFile: "File",
    noSelectionItems: "Nessun elemento selezionabile trovato.", selectionLoadError: "Impossibile caricare gli elementi selezionabili.",
    loadingSelection: "Caricamento degli elementi selezionabili…",
    archiveMode: "Modalità archivio", eachFile: "Uno ZIP per cartella", allFiles: "Un ZIP per tutti i file", archiveName: "Nome archivio",
    keepOriginals: "Mantieni i file originali", patternMode: "Tipo di pattern", wildcard: "Carattere jolly", regularExpression: "Espressione regolare", delimiter: "Delimitatore",
    pattern: "Pattern", patternHelp: "Esempio:  (Disc *) raggruppa le cartelle Disc 1 e Disc 2 e sposta i file in un'unica cartella del gioco.", removeEmpty: "Elimina le sottocartelle vuote",
    fileExtension: "Estensione file", multipleOnly: "Crea playlist solo se ci sono più file corrispondenti",
    noMatching: "Nessuna operazione corrispondente.", browsing: "Seleziona una cartella nella finestra.", errorFolder: "Seleziona una cartella di destinazione valida.",
    missingFolder: "Cartella di destinazione non disponibile"
  }
};

const fieldDefinitions = {
  unzip: [
    { key: "destination", label: "unzipDestination", type: "select", options: [["root", "targetRoot"], ["subfolder", "archiveFolder"]], default: "subfolder" },
    { key: "delete_archive_after_extract", label: "deleteArchiveAfterExtract", type: "checkbox", default: false }
  ],
  zip_files: [
    { key: "mode", label: "archiveMode", type: "select", options: [["each", "eachFile"], ["group", "allFiles"]], default: "each" },
    { key: "archive_name", label: "archiveName", type: "text", default: "collection.zip", only: "group" },
    { key: "keep_originals", label: "keepOriginals", type: "checkbox", default: true }
  ],
  group_to_subfolders: [
    { key: "pattern_mode", label: "patternMode", type: "select", options: [["wildcard", "wildcard"], ["regex", "regularExpression"], ["delimiter", "delimiter"]], default: "wildcard" },
    { key: "pattern", label: "pattern", type: "text", default: " (Disc *)", hint: "patternHelp" }
  ],
  flatten_subfolders: [
    { key: "remove_empty_folders", label: "removeEmpty", type: "checkbox", default: true }
  ],
  create_m3u: [
    { key: "extension", label: "fileExtension", type: "text", default: ".chd" },
    { key: "multiple_only", label: "multipleOnly", type: "checkbox", default: true }
  ]
};

const actionNames = {
  en: ["Extract ZIP files", "Create ZIP archives", "Group files and folders", "Flatten subfolders", "Create M3U playlists"],
  it: ["Estrai file ZIP", "Crea archivi ZIP", "Raggruppa file e cartelle", "Sposta file nella cartella principale", "Crea playlist M3U"]
};
const actionIds = Object.keys(macroDefinitions);
let language = "en";
let activeMacro = "";
let actionDestinationSettings = { destination_enabled: false, destination_folder: "" };
let folderPreview = null;
let templateState = { templates: [], last_used: "" };
let activeOperation = null;
let selectionItems = [];
let pendingSelectedPaths = [];
let homeInitialized = false;
let macroControlsInitialized = false;

function tr(key) {
  const value = translations[language][key];
  return typeof value === "function" ? value : (value || key);
}

function applyTranslations() {
  document.documentElement.lang = language;
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    const key = element.dataset.i18n;
    const value = translations[language][key];
    if (typeof value === "string") element.textContent = value;
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((element) => {
    element.placeholder = translations[language][element.dataset.i18nPlaceholder] || "";
  });
  if (!activeMacro) renderActionCards();
  if (activeMacro) {
    const parameters = readParameters();
    document.getElementById("macro-title").textContent = macroDefinitions[activeMacro].title[language];
    document.getElementById("macro-description").textContent = macroDefinitions[activeMacro].description[language];
    renderFields(parameters);
    setSelectionState(parameters);
    renderTemplateChoices(templateState);
  }
  if (folderPreview) renderFolderPreview(folderPreview);
}

async function request(url, options = {}) {
  const response = await fetch(url, { headers: { "Content-Type": "application/json" }, ...options });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || tr("actionError"));
  return data;
}

async function withLoading(messageKey, operation) {
  if (activeOperation) throw new Error(tr("actionError"));
  const operationId = crypto.randomUUID();
  const previousFocus = document.activeElement;
  const overlay = document.getElementById("loading-overlay");
  const cancelButton = document.getElementById("cancel-operation");
  activeOperation = { id: operationId, cancelRequested: false };
  document.querySelector(".app-shell").inert = true;
  document.querySelector(".app-shell").setAttribute("aria-busy", "true");
  document.body.classList.add("loading-active");
  document.getElementById("loading-message").textContent = tr(messageKey);
  document.getElementById("loading-error").classList.add("hidden");
  const progressElement = document.getElementById("loading-progress");
  progressElement.textContent = "";
  progressElement.classList.add("hidden");
  cancelButton.disabled = false;
  cancelButton.textContent = tr("cancelOperation");
  overlay.classList.remove("hidden");
  overlay.setAttribute("aria-hidden", "false");
  cancelButton.focus();
  let progressRequestActive = false;
  const pollProgress = async () => {
    if (progressRequestActive || activeOperation?.id !== operationId) return;
    progressRequestActive = true;
    try {
      const progress = await request(`/api/operations/${encodeURIComponent(operationId)}/progress`);
      if (activeOperation?.id === operationId && progress.current_item) {
        progressElement.textContent = `${tr("workingOn")}: ${progress.current_item}`;
        progressElement.classList.remove("hidden");
      }
    } catch (error) {
      if (activeOperation?.id === operationId) console.warn("Unable to load operation progress:", error);
    } finally {
      progressRequestActive = false;
    }
  };
  const progressTimer = setInterval(pollProgress, 400);
  pollProgress();
  try {
    return await operation(operationId);
  } finally {
    clearInterval(progressTimer);
    activeOperation = null;
    overlay.classList.add("hidden");
    overlay.setAttribute("aria-hidden", "true");
    document.querySelector(".app-shell").inert = false;
    document.querySelector(".app-shell").removeAttribute("aria-busy");
    document.body.classList.remove("loading-active");
    if (previousFocus?.isConnected) previousFocus.focus();
  }
}

async function cancelActiveOperation() {
  if (!activeOperation || activeOperation.cancelRequested) return;
  const operation = activeOperation;
  const button = document.getElementById("cancel-operation");
  operation.cancelRequested = true;
  button.disabled = true;
  button.textContent = tr("cancelling");
  try {
    await request(`/api/operations/${encodeURIComponent(operation.id)}/cancel`, { method: "POST" });
  } catch (error) {
    if (activeOperation !== operation) return;
    operation.cancelRequested = false;
    button.disabled = false;
    button.textContent = tr("cancelOperation");
    const message = document.getElementById("loading-error");
    message.textContent = error.message;
    message.classList.remove("hidden");
  }
}

function renderActionCards() {
  const container = document.getElementById("action-cards");
  if (!container) return;
  container.innerHTML = actionIds.map((id, index) => {
    const item = macroDefinitions[id];
    return `<button class="action-card" data-macro="${id}"><span class="card-icon">${item.icon}</span><h3>${actionNames[language][index]}</h3><p>${item.description[language]}</p><span class="card-link">${tr("openAction")}</span></button>`;
  }).join("");
  container.querySelectorAll("[data-macro]").forEach((button) => button.addEventListener("click", () => openMacro(button.dataset.macro)));
}

function openMacro(macro, updateHistory = true) {
  if (!macroDefinitions[macro]) return;
  if (updateHistory) history.pushState({ macro, origin: "home" }, "", `/?macro=${encodeURIComponent(macro)}`);
  setupMacro(macro).catch(showSelectionError);
}

function navigateHome(updateHistory = true) {
  if (updateHistory && history.state?.origin === "home" && history.state?.macro) {
    history.back();
    return;
  }
  if (updateHistory) history.pushState({}, "", "/");
  activeMacro = "";
  document.getElementById("home-view").classList.remove("hidden");
  document.getElementById("macro-view").classList.add("hidden");
  if (!folderPreview) {
    const path = localStorage.getItem("romforge-folder");
    if (path) loadFolder(path).catch((error) => console.warn("Unable to load folder preview:", error));
  }
}

function renderFolderPreview(data) {
  folderPreview = data;
  const wrapper = document.getElementById("folder-preview");
  if (!wrapper) return;
  wrapper.classList.remove("hidden");
  document.getElementById("folder-status").textContent = data.root;
  document.getElementById("folder-summary").textContent = tr("folderCount")(data.entries.length);
  document.getElementById("entries").innerHTML = data.entries.length
    ? data.entries.map((entry) => {
      const type = entry.type === "folder" ? "entryFolder" : entry.type === "zip" ? "entryZip" : "entryFile";
      const badge = entry.type === "folder" ? "DIR" : entry.type === "zip" ? "ZIP" : "FILE";
      return `<div class="entry-row"><span class="entry-type">${badge}</span><span class="entry-name">${escapeHtml(entry.name)}</span><span class="extension-count">${tr(type)}</span></div>`;
    }).join("")
    : `<div class="empty-state">${tr("noFolderContents")}</div>`;
  const extensionEntries = Object.entries(data.extensions);
  document.getElementById("extensions").innerHTML = extensionEntries.length
    ? extensionEntries.map(([extension, count]) => `<div class="extension-row"><span>${escapeHtml(extension)}</span><span class="extension-count">${count}</span></div>`).join("")
    : `<div class="empty-state">${tr("noExtensions")}</div>`;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[character]));
}

async function loadFolder(path) {
  if (!path.trim()) throw new Error(tr("errorFolder"));
  const data = await withLoading("loadingScan", (operation_id) => request("/api/folder/preview", {
    method: "POST",
    body: JSON.stringify({ path, operation_id })
  }));
  if (data.cancelled) return false;
  renderFolderPreview(data);
  await loadSettings();
  return true;
}

async function loadSettings(syncExclusions = false) {
  const settings = await request("/api/settings");
  const languageSelect = document.getElementById("language");
  if (languageSelect && settings.language !== language) {
    language = settings.language;
    languageSelect.value = language;
    applyTranslations();
  }
  const recent = document.getElementById("recent-folders");
  if (recent) {
    recent.innerHTML = `<option value="">${tr("recentFolders")}</option>` + settings.recent_folders.map((path) => `<option value="${escapeHtml(path)}">${escapeHtml(path)}</option>`).join("");
  }
  const logLevel = document.getElementById("log-level");
  if (logLevel && settings.log_level) {
    logLevel.value = settings.log_level;
    logLevel.dataset.previousLevel = settings.log_level;
  }
  if (syncExclusions) {
    document.getElementById("exclude-patterns").value = settings.exclude_patterns.join("\n");
  }
}

function renderFields(parameters = {}) {
  const container = document.getElementById("macro-fields");
  if (!container || !activeMacro) return;
  container.innerHTML = fieldDefinitions[activeMacro].map((field) => {
    const current = parameters[field.key] ?? field.default;
    if (field.type === "checkbox") {
      return `<label class="check-field"><input type="checkbox" data-field="${field.key}" ${current ? "checked" : ""}><span>${tr(field.label)}</span></label>`;
    }
    if (field.type === "select") {
      return `<div class="field"><label for="field-${field.key}">${tr(field.label)}</label><select id="field-${field.key}" data-field="${field.key}">${field.options.map(([value, key]) => `<option value="${value}" ${current === value ? "selected" : ""}>${tr(key)}</option>`).join("")}</select></div>`;
    }
    return `<div class="field ${field.only ? `only-${field.only}` : ""}"><label for="field-${field.key}">${tr(field.label)}</label><input id="field-${field.key}" type="text" data-field="${field.key}" value="${escapeHtml(current)}">${field.hint ? `<div class="field-hint">${tr(field.hint)}</div>` : ""}</div>`;
  }).join("");
  container.querySelectorAll("[data-field]").forEach((element) => element.addEventListener("change", updateConditionalFields));
  renderAlternateDestination(parameters);
  updateConditionalFields();
}

function renderAlternateDestination(parameters = {}) {
  const enabled = document.getElementById("use-alternate-destination");
  const path = document.getElementById("alternate-destination-path");
  if (!enabled || !path || !activeMacro) return;
  enabled.checked = parameters.destination_enabled ?? actionDestinationSettings.destination_enabled;
  path.value = parameters.destination_folder ?? actionDestinationSettings.destination_folder;
  document.getElementById("alternate-destination-controls").classList.toggle("hidden", !enabled.checked);
}

async function saveActionDestinationSettings() {
  const settings = {
    destination_enabled: document.getElementById("use-alternate-destination").checked,
    destination_folder: document.getElementById("alternate-destination-path").value.trim()
  };
  actionDestinationSettings = await request(`/api/action-settings/${activeMacro}`, {
    method: "PUT",
    body: JSON.stringify(settings)
  });
}

function showMacroSettingsError(error) {
  document.getElementById("result-panel").classList.remove("hidden");
  document.getElementById("result-content").innerHTML = `<div class="result-notice">${escapeHtml(error.message || tr("actionError"))}</div>`;
  console.error("Unable to load or save macro settings:", error);
}

function updateConditionalFields() {
  const mode = document.querySelector('[data-field="mode"]')?.value;
  document.querySelectorAll(".only-group").forEach((element) => element.classList.toggle("hidden", mode !== "group"));
  if (activeMacro === "create_m3u" && document.getElementById("selection-mode").value === "files") {
    renderSelectionItems();
  }
}

function selectedPathsFromView() {
  return [...document.querySelectorAll("[data-selection-path]:checked")]
    .map((element) => element.dataset.selectionPath);
}

function renderSelectionItems() {
  const container = document.getElementById("selection-list");
  if (!container) return;
  const selected = new Set(pendingSelectedPaths);
  const mode = document.getElementById("selection-mode").value;
  const extension = document.querySelector('[data-field="extension"]')?.value.trim().toLocaleLowerCase();
  const normalizedExtension = extension && extension.startsWith(".") ? extension : `.${extension || ""}`;
  const visibleItems = selectionItems.filter((item) => mode === "files"
    ? item.type !== "folder"
      && (activeMacro !== "create_m3u" || item.path.toLocaleLowerCase().endsWith(normalizedExtension))
    : mode === "folders" && item.type === "folder");
  if (!visibleItems.length) {
    container.innerHTML = `<div class="empty-state">${tr("noSelectionItems")}</div>`;
  } else {
    container.innerHTML = visibleItems.map((item) => {
      const label = tr(`selectionItem${item.type[0].toUpperCase()}${item.type.slice(1)}`);
      return `<label class="selection-item"><input type="checkbox" data-selection-path="${escapeHtml(item.path)}" ${selected.has(item.path) ? "checked" : ""}><span class="entry-type">${label}</span><span class="selection-item-path">${escapeHtml(item.path)}</span></label>`;
    }).join("");
    container.querySelectorAll("[data-selection-path]").forEach((input) => {
      input.addEventListener("change", () => {
        pendingSelectedPaths = selectedPathsFromView();
      });
    });
  }
  filterSelectionItems();
}

function setSelectionState(parameters = {}) {
  const mode = document.getElementById("selection-mode");
  pendingSelectedPaths = Array.isArray(parameters.selected_paths)
    ? parameters.selected_paths.filter((path) => typeof path === "string")
    : [];
  let selectionMode = parameters.selection_mode;
  if (selectionMode === "selected") {
    const selectedTypes = new Set(
      selectionItems
        .filter((item) => pendingSelectedPaths.includes(item.path))
        .map((item) => item.type)
    );
    selectionMode = selectedTypes.has("folder") && selectedTypes.size === 1 ? "folders" : "files";
  }
  mode.value = ["all_files", "all_folders", "files", "folders"].includes(selectionMode) ? selectionMode : "all";
  renderSelectionItems();
  updateSelectionVisibility();
}

function updateSelectionVisibility() {
  const isSelected = ["files", "folders"].includes(document.getElementById("selection-mode").value);
  document.getElementById("selection-picker").classList.toggle("hidden", !isSelected);
}

function filterSelectionItems() {
  const query = document.getElementById("selection-search").value.trim().toLocaleLowerCase();
  document.querySelectorAll(".selection-item").forEach((item) => {
    item.classList.toggle("hidden", query && !item.textContent.toLocaleLowerCase().includes(query));
  });
}

function showSelectionError(error) {
  const message = document.getElementById("selection-error");
  if (!message) return;
  message.textContent = error?.message || tr("selectionLoadError");
  message.classList.remove("hidden");
  console.error("Unable to load selectable items:", error);
}

function readParameters() {
  const parameters = {};
  document.querySelectorAll("#macro-fields [data-field]").forEach((element) => {
    parameters[element.dataset.field] = element.type === "checkbox" ? element.checked : element.value;
  });
  parameters.selection_mode = document.getElementById("selection-mode").value;
  parameters.selected_paths = selectedPathsFromView();
  parameters.destination_enabled = document.getElementById("use-alternate-destination").checked;
  parameters.destination_folder = parameters.destination_enabled
    ? document.getElementById("alternate-destination-path").value.trim()
    : "";
  return parameters;
}

function renderTemplateChoices(state) {
  templateState = state;
  const select = document.getElementById("template-select");
  if (!select) return;
  select.innerHTML = `<option value="">${tr("chooseTemplate")}</option>` + state.templates.map((template) => `<option value="${escapeHtml(template.name)}">${escapeHtml(template.name)}</option>`).join("");
  select.value = state.last_used || "";
}

async function loadTemplates() {
  templateState = await request(`/api/templates/${activeMacro}`);
  renderTemplateChoices(templateState);
  const selected = templateState.templates.find((item) => item.name === templateState.last_used);
  const parameters = selected ? selected.parameters : {};
  renderFields(parameters);
  setSelectionState(parameters);
  await saveActionDestinationSettings();
}

function saveWindowGeometry() {
  let maximized = false;
  try { maximized = window.outerWidth >= screen.availWidth - 10 && window.outerHeight >= screen.availHeight - 10; } catch (error) { console.warn("Unable to detect window state:", error); }
  const geometry = { x: Math.max(0, window.screenX), y: Math.max(0, window.screenY), width: window.outerWidth, height: window.outerHeight, maximized };
  request("/api/windows/main", { method: "PUT", body: JSON.stringify({ geometry }), keepalive: true }).catch((error) => console.warn("Unable to save window geometry:", error));
}

async function restoreWindowGeometry() {
  try {
    const windows = await request("/api/windows");
    const geometry = windows.main;
    if (!geometry || geometry.maximized) return;
    window.moveTo(geometry.x, geometry.y);
    window.resizeTo(geometry.width, geometry.height);
  } catch (error) { console.warn("Unable to restore window geometry:", error); }
}

function renderResult(data, isRun) {
  const panel = document.getElementById("result-panel");
  panel.classList.remove("hidden");
  document.getElementById("result-title").textContent = isRun ? tr("run") : tr("previewResults");
  document.getElementById("result-summary").textContent = data.cancelled
    ? `${tr("cancelled")} ${data.completed?.length || 0} ${tr("completed")}.`
    : isRun
      ? `${data.completed?.length || 0} ${tr("completed")}. ${data.failed?.length || 0} ${tr("failures").toLowerCase()}.`
      : tr("previewDone");
  const badge = document.getElementById("result-badge");
  badge.textContent = data.cancelled ? tr("cancelledBadge") : isRun ? tr("runDone") : tr("dryRun");
  badge.className = `badge ${data.cancelled ? "cancelled" : isRun ? "success" : "preview"}`;
  const blocks = [];
  const rows = isRun ? (data.completed || []) : (data.operations || []);
  if (data.cancelled) {
    blocks.push(`<div class="result-notice">${tr("cancelled")}</div>`);
  }
  if (rows.length) {
    blocks.push(`<div class="result-group">${tr("operations")} · ${rows.length}</div><table class="result-table"><thead><tr><th>${tr("from")}</th><th>${tr("to")}</th><th>${tr("status")}</th></tr></thead><tbody>${rows.map((row) => `<tr><td>${escapeHtml(row.source)}</td><td>${escapeHtml(row.destination)}</td><td>${tr(row.action || "completed")}</td></tr>`).join("")}</tbody></table>`);
  } else if (!data.cancelled) blocks.push(`<div class="empty-state">${tr("noMatching")}</div>`);
  for (const [key, label] of [["ignored", "ignored"], ["conflicts", "conflicts"], ["failed", "failures"]]) {
    const items = data[key] || [];
    if (items.length) {
      blocks.push(`<div class="result-group">${tr(label)} · ${items.length}</div><table class="result-table"><tbody>${items.map((item) => `<tr><td>${escapeHtml(item.source || "")}</td><td>${escapeHtml(item.destination || "")}</td><td>${escapeHtml(item.reason || "")}</td></tr>`).join("")}</tbody></table>`);
    }
  }
  const generated = data.generated || [];
  if (generated.length) blocks.push(`<div class="result-group">${tr("generated")} · ${generated.length}</div><div class="result-table">${generated.map((name) => `<div class="entry-row">${escapeHtml(name)}</div>`).join("")}</div>`);
  const deletedArchives = isRun ? data.deleted_archives : data.archives_to_delete;
  if (deletedArchives?.length) {
    const label = isRun ? "deletedArchives" : "archivesToDelete";
    blocks.push(`<div class="result-group">${tr(label)} · ${deletedArchives.length}</div><div class="result-table">${deletedArchives.map((name) => `<div class="entry-row">${escapeHtml(name)}</div>`).join("")}</div>`);
  }
  if (data.removed_folders?.length) blocks.push(`<div class="result-group">${tr("removeEmpty")} · ${data.removed_folders.length}</div>`);
  document.getElementById("result-content").innerHTML = blocks.join("");
}

async function executeAction(isRun) {
  const path = localStorage.getItem("romforge-folder");
  if (!path) {
    document.getElementById("result-panel").classList.remove("hidden");
    document.getElementById("result-content").innerHTML = `<div class="result-notice">${tr("noFolder")}</div>`;
    return;
  }
  const parameters = readParameters();
  if (parameters.destination_enabled && !parameters.destination_folder) {
    document.getElementById("result-panel").classList.remove("hidden");
    document.getElementById("result-content").innerHTML = `<div class="result-notice">${tr("destinationRequired")}</div>`;
    document.getElementById("alternate-destination-path").focus();
    return;
  }
  const payload = { root: path, parameters, conflict_policy: document.getElementById("conflict-policy").value };
  let result;
  try {
    result = await withLoading("loadingAction", (operation_id) => request(
      `/api/action/${activeMacro}/${isRun ? "run" : "preview"}`,
      { method: "POST", body: JSON.stringify({ ...payload, operation_id }) }
    ));
  } catch (error) {
    document.getElementById("result-panel").classList.remove("hidden");
    document.getElementById("result-content").innerHTML = `<div class="result-notice">${escapeHtml(error.message)}</div>`;
    return;
  }
  renderResult(result, isRun);
  if (isRun) {
    const macro = activeMacro;
    folderPreview = null;
    try {
      await loadFolder(path);
      if (macro === activeMacro) await loadSelectionItems(macro, false);
    } catch (error) {
      const notice = document.createElement("div");
      notice.className = "result-notice";
      notice.textContent = `${tr("refreshFailed")} ${error.message}`;
      document.getElementById("result-content").append(notice);
      console.error("Unable to refresh folder after action:", error);
    }
  }
}

function setupHome(skipInitialScan = false) {
  document.getElementById("home-view").classList.remove("hidden");
  document.getElementById("macro-view").classList.add("hidden");
  if (homeInitialized) return;
  homeInitialized = true;
  const pathInput = document.getElementById("folder-path");
  const storedPath = localStorage.getItem("romforge-folder");
  if (storedPath) pathInput.value = storedPath;
  document.getElementById("inspect-folder").addEventListener("click", async () => {
    const error = document.getElementById("folder-error");
    error.classList.add("hidden");
    try {
      if (await loadFolder(pathInput.value)) {
        localStorage.setItem("romforge-folder", pathInput.value.trim());
      }
    } catch (exception) {
      error.textContent = exception.message;
      error.classList.remove("hidden");
    }
  });
  document.getElementById("browse-folder").addEventListener("click", async () => {
    try {
      const selected = await request("/api/folder/browse", { method: "POST" });
      if (selected.path) {
        pathInput.value = selected.path;
        if (await loadFolder(selected.path)) localStorage.setItem("romforge-folder", selected.path);
      }
    } catch (error) {
      document.getElementById("folder-error").textContent = error.message;
      document.getElementById("folder-error").classList.remove("hidden");
    }
  });
  document.getElementById("recent-folders").addEventListener("change", (event) => {
    if (event.target.value) pathInput.value = event.target.value;
  });
  document.getElementById("refresh-folder").addEventListener("click", () => loadFolder(pathInput.value).catch((error) => {
    document.getElementById("folder-error").textContent = error.message;
    document.getElementById("folder-error").classList.remove("hidden");
  }));
  document.getElementById("save-exclusions").addEventListener("click", async () => {
    const status = document.getElementById("exclusion-status");
    const patterns = document.getElementById("exclude-patterns").value
      .split(/\r?\n/)
      .map((pattern) => pattern.trim())
      .filter(Boolean);
    status.classList.remove("error");
    try {
      const settings = await request("/api/settings", {
        method: "PUT",
        body: JSON.stringify({ language, exclude_patterns: patterns })
      });
      document.getElementById("exclude-patterns").value = settings.exclude_patterns.join("\n");
      document.getElementById("log-level").value = settings.log_level;
      document.getElementById("log-level").dataset.previousLevel = settings.log_level;
      status.textContent = tr("exclusionsSaved");
      const path = localStorage.getItem("romforge-folder");
      if (path) await loadFolder(path);
    } catch (error) {
      status.classList.add("error");
      status.textContent = error.message;
    }
  });
  document.getElementById("log-level").addEventListener("change", async (event) => {
    const levelSelect = event.target;
    const previousLevel = levelSelect.dataset.previousLevel || "INFO";
    const status = document.getElementById("log-status");
    status.classList.remove("error");
    try {
      const settings = await request("/api/settings", {
        method: "PUT",
        body: JSON.stringify({ language, log_level: levelSelect.value })
      });
      levelSelect.value = settings.log_level;
      levelSelect.dataset.previousLevel = settings.log_level;
      status.textContent = tr("logLevelSaved");
    } catch (error) {
      levelSelect.value = previousLevel;
      status.classList.add("error");
      status.textContent = error.message;
    }
  });
  renderActionCards();
  loadSettings(true).then(() => {
    const activePath = localStorage.getItem("romforge-folder");
    if (activePath && !skipInitialScan) loadFolder(activePath).catch((error) => console.warn("Unable to load folder preview:", error));
  }).catch((error) => console.error("Unable to load settings:", error));
  restoreWindowGeometry();
}

function bindMacroControls() {
  if (macroControlsInitialized) return;
  macroControlsInitialized = true;
  document.getElementById("template-select").addEventListener("change", async (event) => {
    const macro = activeMacro;
    const name = event.target.value;
    try {
      await request(`/api/templates/${macro}/last-used`, { method: "PUT", body: JSON.stringify({ name }) });
      if (macro !== activeMacro) return;
      const chosen = templateState.templates.find((template) => template.name === name);
      const parameters = chosen ? chosen.parameters : {};
      renderFields(parameters);
      setSelectionState(parameters);
      await saveActionDestinationSettings();
    } catch (error) { showMacroSettingsError(error); }
  });
  document.getElementById("save-template").addEventListener("click", async () => {
    const macro = activeMacro;
    const nameInput = document.getElementById("template-name");
    const name = nameInput.value.trim();
    if (!name) { alert(tr("enterTemplateName")); nameInput.focus(); return; }
    try {
      const state = await request(`/api/templates/${macro}`, { method: "PUT", body: JSON.stringify({ name, parameters: readParameters() }) });
      if (macro !== activeMacro) return;
      renderTemplateChoices(state);
      document.getElementById("template-select").value = name;
    } catch (error) { alert(error.message); }
  });
  document.getElementById("dry-run").addEventListener("click", () => executeAction(false));
  document.getElementById("run-action").addEventListener("click", async () => {
    if (!confirm(language === "it" ? "Eseguire l'operazione sui file?" : "Run this operation on your files?")) return;
    await executeAction(true);
  });
  document.getElementById("selection-mode").addEventListener("change", () => {
    pendingSelectedPaths = [];
    renderSelectionItems();
    updateSelectionVisibility();
  });
  document.getElementById("selection-search").addEventListener("input", filterSelectionItems);
  document.getElementById("use-alternate-destination").addEventListener("change", async (event) => {
    const enabled = event.target.checked;
    document.getElementById("alternate-destination-controls").classList.toggle("hidden", !enabled);
    try { await saveActionDestinationSettings(); } catch (error) { showMacroSettingsError(error); }
  });
  document.getElementById("alternate-destination-path").addEventListener("change", async () => {
    try { await saveActionDestinationSettings(); } catch (error) { showMacroSettingsError(error); }
  });
  document.getElementById("browse-alternate-destination").addEventListener("click", async () => {
    const pathInput = document.getElementById("alternate-destination-path");
    try {
      const selected = await request(
        "/api/folder/browse",
        { method: "POST", body: JSON.stringify({ path: pathInput.value.trim() }) }
      );
      if (selected.path) {
        pathInput.value = selected.path;
        await saveActionDestinationSettings();
      }
    } catch (error) {
      showMacroSettingsError(error);
    }
  });
}

async function loadSelectionItems(macro, showLoading = true) {
  const root = localStorage.getItem("romforge-folder");
  selectionItems = [];
  renderSelectionItems();
  const error = document.getElementById("selection-error");
  error.classList.add("hidden");
  if (!root) return;
  const fetchItems = (operation_id) => request(
    `/api/action/${macro}/selection`,
    { method: "POST", body: JSON.stringify({ root, ...(operation_id ? { operation_id } : {}) }) }
  );
  const result = showLoading
    ? await withLoading("loadingSelection", fetchItems)
    : await fetchItems();
  if (result.cancelled || macro !== activeMacro) return;
  selectionItems = result.items;
  renderSelectionItems();
}

async function setupMacro(macro) {
  activeMacro = macro;
  actionDestinationSettings = await request(`/api/action-settings/${macro}`);
  document.getElementById("home-view").classList.add("hidden");
  document.getElementById("macro-view").classList.remove("hidden");
  document.getElementById("result-panel").classList.add("hidden");
  const item = macroDefinitions[macro];
  document.getElementById("macro-icon").textContent = item.icon;
  document.getElementById("macro-title").textContent = item.title[language];
  document.getElementById("macro-description").textContent = item.description[language];
  selectionItems = [];
  renderFields();
  setSelectionState({});
  try {
    await loadSelectionItems(macro);
  } catch (error) {
    showSelectionError(error);
  }
  if (macro !== activeMacro) return;
  await loadTemplates();
}

document.addEventListener("DOMContentLoaded", async () => {
  document.getElementById("cancel-operation").addEventListener("click", cancelActiveOperation);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && activeOperation) {
      event.preventDefault();
      cancelActiveOperation();
    }
  });
  const query = new URLSearchParams(location.search);
  const macro = query.get("macro");
  try {
    const settings = await request("/api/settings");
    language = settings.language || "en";
    document.getElementById("language").value = language;
  } catch (error) { console.error("Unable to load settings:", error); }
  applyTranslations();
  document.getElementById("language").addEventListener("change", async (event) => {
    language = event.target.value;
    applyTranslations();
    await request("/api/settings", { method: "PUT", body: JSON.stringify({ language }) });
    if (!activeMacro) loadSettings().catch((error) => console.error("Unable to load settings:", error));
  });
  setupHome(Boolean(macro && macroDefinitions[macro]));
  bindMacroControls();
  document.querySelector(".brand").addEventListener("click", (event) => {
    event.preventDefault();
    navigateHome();
  });
  document.querySelector(".back-link").addEventListener("click", (event) => {
    event.preventDefault();
    navigateHome();
  });
  window.addEventListener("popstate", () => {
    const currentMacro = new URLSearchParams(location.search).get("macro");
    if (currentMacro && macroDefinitions[currentMacro]) openMacro(currentMacro, false);
    else navigateHome(false);
  });
  if (macro && macroDefinitions[macro]) openMacro(macro, false);
  window.addEventListener("resize", saveWindowGeometry);
  window.addEventListener("beforeunload", saveWindowGeometry);
  window.setInterval(saveWindowGeometry, 5000);
});
