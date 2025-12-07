// main.js - SimRacePro WebView UI

let configCache = null;
let saving = false;

// -----------------------------
// Element helpers
// -----------------------------
const $ = (id) => document.getElementById(id);
const debugCheckbox = () => $("DebugMode");
const hbCheckbox = () => $("Handbrake");
const manualCheckbox = () => $("Manual");
const keyboardCheckbox = () => $("Keyboard");
const comSelect = () => $("COMPort");
const btnPlay = () => $("btn-play");
const btnStop = () => $("btn-stop");
const btnClose = () => $("btn-close");
const toastEl = () => $("toast");

// -----------------------------
// Toast helper
// -----------------------------
let toastTimeout = null;

function showToast(message, durationMs = 2000) {
	const t = toastEl();
	if (!t) return;
	t.textContent = message;
	t.classList.add("show");
	if (toastTimeout) clearTimeout(toastTimeout);
	toastTimeout = setTimeout(() => {
		t.classList.remove("show");
	}, durationMs);
}

// -----------------------------
// Config helpers
// -----------------------------
function getFromPath(obj, path) {
	if (!obj) return undefined;
	const parts = path.split(".");
	let cur = obj;
	for (const p of parts) {
		if (cur == null || typeof cur !== "object") return undefined;
		cur = cur[p];
	}
	return cur;
}

function setToPath(obj, path, value) {
	const parts = path.split(".");
	let cur = obj;
	for (let i = 0; i < parts.length - 1; i++) {
		const p = parts[i];
		if (typeof cur[p] !== "object" || cur[p] === null) {
			cur[p] = {};
		}
		cur = cur[p];
	}
	cur[parts[parts.length - 1]] = value;
}

// Debounced save to backend
let saveTimeout = null;
function debounceSaveConfig() {
	if (saveTimeout) clearTimeout(saveTimeout);
	if (!configCache) return;

	saveTimeout = setTimeout(async () => {
		if (typeof pywebview === "undefined" || !pywebview.api) return;
		try {
			saving = true;
			await pywebview.api.save_config(configCache);
			showToast("Configuration saved");
		} catch (err) {
			console.error("save_config error:", err);
			showToast("Failed to save config");
		} finally {
			saving = false;
		}
	}, 250);
}

function updateConfig(path, value) {
	if (!configCache) return;
	setToPath(configCache, path, value);
	debounceSaveConfig();
}

// -----------------------------
// UI ↔ Config binding
// -----------------------------
function applyConfigToUI() {
	if (!configCache) return;

	// Debug: use a single "DebugMode" toggle to control both debug flags
	const debugEnabled =
		!!getFromPath(configCache, "debug.serial_logs") ||
		!!getFromPath(configCache, "debug.raw_gxgy");
	if (debugCheckbox()) {
		debugCheckbox().checked = debugEnabled;
	}

	// Modules
	if (hbCheckbox()) {
		hbCheckbox().checked = !!getFromPath(
			configCache,
			"modules.handbrake_enabled",
		);
	}
	if (manualCheckbox()) {
		manualCheckbox().checked = !!getFromPath(
			configCache,
			"modules.manual_tx_enabled",
		);
	}
	if (keyboardCheckbox()) {
		keyboardCheckbox().checked = !!getFromPath(
			configCache,
			"modules.keyboard_sim_enabled",
		);
	}
}

// -----------------------------
// Serial ports
// -----------------------------
async function loadSerialPorts() {
	const select = comSelect();
	if (!select) return;
	if (typeof pywebview === "undefined" || !pywebview.api) {
		console.warn("pywebview.api not available in loadSerialPorts");
		return;
	}

	select.innerHTML = "";

	let ports = [];
	try {
		ports = await pywebview.api.list_serial_ports();
		console.log("Available serial ports:", ports);
	} catch (err) {
		console.error("list_serial_ports error:", err);
		showToast("Failed to list serial ports");
	}

	if (!ports || ports.length === 0) {
		const opt = document.createElement("option");
		opt.value = "";
		opt.textContent = "No ports";
		opt.disabled = true;
		opt.selected = true;
		select.appendChild(opt);
		return;
	}

	ports.forEach((port) => {
		const opt = document.createElement("option");
		opt.value = port;
		opt.textContent = port;
		select.appendChild(opt);
	});

	// Try to select the port stored in config
	const cfgPort = getFromPath(configCache, "serial.port");
	if (cfgPort && ports.includes(cfgPort)) {
		select.value = cfgPort;
	} else {
		// Fallback: first port
		select.value = ports[0];
		updateConfig("serial.port", select.value);
	}
}

// -----------------------------
// Buttons state (placeholder)
// -----------------------------
function updateButtonsUI(isRunning = false) {
	const play = btnPlay();
	const stop = btnStop();
	if (!play || !stop) return;

	if (isRunning) {
		// When simulator is running:
		// - hide PLAY
		// - show STOP
		// - disable PLAY to avoid double-click issues
		play.disabled = true;
		play.style.display = "none";

		stop.disabled = false;
		stop.style.display = "inline-flex"; // matches your button flex style
	} else {
		// When simulator is stopped:
		// - show PLAY
		// - hide STOP
		play.disabled = false;
		play.style.display = "inline-flex";

		stop.disabled = false;
		stop.style.display = "none";
	}
}

// -----------------------------
// Event handlers
// -----------------------------
function attachEventHandlers() {
	// Debug toggle
	if (debugCheckbox()) {
		debugCheckbox().addEventListener("change", (ev) => {
			const checked = ev.target.checked;
			updateConfig("debug.serial_logs", checked);
		});
	}

	// Modules
	if (hbCheckbox()) {
		hbCheckbox().addEventListener("change", (ev) => {
			updateConfig("modules.handbrake_enabled", ev.target.checked);
		});
	}
	if (manualCheckbox()) {
		manualCheckbox().addEventListener("change", (ev) => {
			updateConfig("modules.manual_tx_enabled", ev.target.checked);
		});
	}
	if (keyboardCheckbox()) {
		keyboardCheckbox().addEventListener("change", (ev) => {
			updateConfig("modules.keyboard_sim_enabled", ev.target.checked);
		});
	}

	// COM port select
	if (comSelect()) {
		comSelect().addEventListener("change", (ev) => {
			const value = ev.target.value;
			updateConfig("serial.port", value);
			showToast(`COM port set to ${value}`);
		});
	}

	// PLAY
	if (btnPlay()) {
		btnPlay().addEventListener("click", async () => {
			if (typeof pywebview === "undefined" || !pywebview.api) {
				showToast("Backend not available");
				return;
			}
			try {
				const debugOn = !!(debugCheckbox() && debugCheckbox().checked);
                btnPlay().textContent = "Launching"
                btnPlay().disabled = "disabled";
				await pywebview.api.start_sim(debugOn);
				showToast(
					debugOn
						? "Simulator started (debug console)"
						: "Simulator started",
				);
				updateButtonsUI(true);
			} catch (err) {
				console.error("start_sim error:", err);
				showToast("Failed to start simulator");
			}
		});
	}

	// STOP
	if (btnStop()) {
		btnStop().addEventListener("click", async () => {
			if (typeof pywebview === "undefined" || !pywebview.api) {
				showToast("Backend not available");
				return;
			}
			try {
				const stopped = await pywebview.api.stop_sim();
				if (stopped) {
					showToast("Simulator stopped");
				} else {
					showToast("Simulator was not running");
				}
                btnPlay().textContent = "Start"
                btnPlay().disabled = "enabled";
				updateButtonsUI(false);
			} catch (err) {
				console.error("stop_sim error:", err);
				showToast("Failed to stop simulator");
			}
		});
	}

	// CLOSE
	if (btnClose()) {
		btnClose().addEventListener("click", async () => {
			if (typeof pywebview === "undefined" || !pywebview.api) {
				window.close();
				return;
			}
			try {
				await pywebview.api.quit();
			} catch (err) {
				console.error("quit error:", err);
				window.close();
			}
		});
	}
}

// -----------------------------
// Init
// -----------------------------
async function init() {
	console.log("SimRacePro WebView init, pywebview =", typeof pywebview);

	if (typeof pywebview === "undefined" || !pywebview.api) {
		console.warn("pywebview.api not available in init");
		return;
	}

	try {
		// Load configuration
		configCache = await pywebview.api.get_config();
		console.log("Loaded config:", configCache);
		applyConfigToUI();

		// Load serial ports and select the right one
		await loadSerialPorts();

		// Attach buttons and other listeners
		attachEventHandlers();

		updateButtonsUI(false);
		showToast("SimRacePro GUI ready");
	} catch (err) {
		console.error("Init error:", err);
		showToast("Failed to initialize GUI");
	}
}

window.addEventListener("pywebviewready", () => {
	console.log("pywebviewready event fired");
	init();
});


// If you want to test index.html directly in a browser, you can uncomment:
// window.addEventListener("DOMContentLoaded", () => { init(); });
// but that will run without a backend, so many calls will fail.
