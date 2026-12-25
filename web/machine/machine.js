const $ = (id) => document.getElementById(id);
const screenCanvas = $("screen");
const modes = {
  enhanced: "386 Enhanced Mode",
  standard: "Standard Mode",
  dos: "MS-DOS 4.00",
};
let pc,
  disk,
  mode,
  ready = false,
  paused = false,
  loading = true,
  db,
  notice,
  led;
function message(text, ms) {
  clearTimeout(notice);
  $("message").textContent = text;
  $("message").hidden = !text;
  if (ms) notice = setTimeout(() => message(""), ms);
}
function database() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open("win311-emulated-cpu", 1);
    req.onupgradeneeded = () => req.result.createObjectStore("drives");
    req.onerror = () => reject(req.error);
    req.onsuccess = () => resolve(req.result);
  });
}
function store(action, data) {
  return new Promise((resolve, reject) => {
    if (!db) return reject(Error("Browser storage is unavailable"));
    const tx = db.transaction(
      "drives",
      action === "get" ? "readonly" : "readwrite",
    );
    const drives = tx.objectStore("drives");
    const req = action === "put" ? drives.put(data, "C") : drives[action]("C");
    tx.oncomplete = () => resolve(req.result);
    tx.onabort = () => reject(tx.error);
  });
}
function hasWindows(image) {
  return [...image.files()].some((file) => file.name === "WINDOWS\\WIN.COM");
}
function compress(buffer) {
  const stream = new Blob([buffer])
    .stream()
    .pipeThrough(new CompressionStream("gzip"));
  return new Response(stream).blob();
}
async function readImage(file) {
  const size = 65 * 16 * 63 * 512;
  const data = new Uint8Array(size);
  let stream = file.stream();
  if (/\.gz$/i.test(file.name))
    stream = stream.pipeThrough(new DecompressionStream("gzip"));
  let offset = 0;
  for await (const chunk of stream) {
    if (offset + chunk.length > size) throw Error("Image is too large");
    data.set(chunk, offset);
    offset += chunk.length;
  }
  if (offset !== size) throw Error("Wrong disk size");
  const image = new DosDisk(data.buffer);
  image.boot(null);
  const names = new Set([...image.files()].map((f) => f.name));
  for (const name of ["IO.SYS", "MSDOS.SYS", "COMMAND.COM", "AUTOEXEC.BAT"])
    if (!names.has(name)) throw Error("Missing " + name);
  return image;
}
$("importDisk").onchange = async (event) => {
  const input = event.target;
  const file = input.files[0];
  if (!file) return;
  input.disabled = true;
  const status = $("importStatus");
  status.textContent = "Checking disk…";
  try {
    const image = await readImage(file);
    if (
      !$("filePanel").open ||
      !confirm(
        "Replace the current and saved C: drive with " +
          file.name +
          "? Download the current disk first to keep your work.",
      )
    ) {
      status.textContent = "Disk unchanged.";
      return;
    }
    status.textContent = "Saving disk…";
    await store("put", await compress(image.buffer));
    location.replace("./");
  } catch (e) {
    status.textContent = "Could not load disk. " + e.message;
  } finally {
    input.value = "";
    input.disabled = false;
  }
};
async function start() {
  db = await database().catch(() => null);
  let saved = await store("get").catch(() => null);
  let stream;
  if (saved) stream = saved.stream();
  else {
    const res = await fetch("dos.img.gz");
    if (!res.ok) throw Error("Hard disk not found");
    stream = res.body;
  }
  disk = new DosDisk(
    await new Response(
      stream.pipeThrough(new DecompressionStream("gzip")),
    ).arrayBuffer(),
  );
  const windows = hasWindows(disk);
  $("title").textContent = windows ? "Windows 3.1" : "x86 PC";
  $("dosHint").hidden = windows;
  for (const option of document.querySelectorAll('input[name="mode"]'))
    option.disabled = !windows && option.value !== "dos";
  mode = disk.boot(
    windows ? new URLSearchParams(location.search).get("mode") : "dos",
  );
  document.querySelector('input[value="' + mode + '"]').checked = true;
  message("Starting BIOS…");
  pc = new V86({
    screen: { container: screenCanvas, use_graphical_text: true },
    wasm_path: "v86.wasm",
    bios: { url: "seabios.bin" },
    vga_bios: { url: "vgabios.bin" },
    hda: { buffer: disk.buffer },
    memory_size: 16 << 20,
    vga_memory_size: 2 << 20,
    boot_order: 0x132,
    autostart: true,
    disable_mouse: true,
  });
  pc.add_listener("emulator-ready", () => {
    loading = false;
    $("state").textContent = "SeaBIOS";
    message("");
    screenCanvas.focus();
  });
  pc.add_listener("screen-set-size", ([w, h, bpp]) => {
    ready = bpp > 0 && w === 640 && h === 480;
    $("state").textContent = ready
      ? mode === "dos"
        ? "Windows 3.1"
        : modes[mode]
      : "MS-DOS 4.00";
    $("vga").textContent = (bpp ? "VGA " : "Text ") + w + " × " + h;
    if (!ready) {
      x = 320;
      y = 240;
      events.length = 0;
    }
  });
  function flash() {
    $("drive").classList.add("busy");
    clearTimeout(led);
    led = setTimeout(() => $("drive").classList.remove("busy"), 110);
  }
  pc.add_listener("ide-read-end", flash);
  pc.add_listener("ide-write-end", flash);
  let prev = 0,
    time = performance.now();
  setInterval(() => {
    const now = performance.now(),
      n = pc.get_instruction_counter();
    $("speed").textContent =
      Math.round(((n - prev) >>> 0) / 1000 / (now - time)) + " MIPS";
    time = now;
    prev = n;
  }, 1000);
}
async function snapshot() {
  const running = pc.is_running();
  if (running) await pc.stop();
  try {
    return disk.buffer.slice(0);
  } finally {
    if (running) await pc.run();
  }
}
async function save(next) {
  if (loading) return;
  $("save").disabled = $("restart").disabled = true;
  try {
    const copy = new DosDisk(await snapshot());
    if (next) copy.boot(next);
    await store("put", await compress(copy.buffer));
    if (next) {
      location.replace("./?mode=" + next);
      return;
    }
    message("Drive C saved in this browser", 2100);
  } catch (e) {
    message("Save failed. Use Files to download the disk.", 4500);
    console.error(e);
  } finally {
    $("save").disabled = $("restart").disabled = false;
    screenCanvas.focus();
  }
}
$("save").onclick = () => save();
$("restart").onclick = () => {
  const next = document.querySelector("input[name=mode]:checked").value;
  $("machinePanel").close();
  save(next);
};
$("reset").onclick = async () => {
  if (
    !confirm(
      "Erase this PC’s saved drive, including documents, and restart with the original disk?",
    )
  )
    return;
  if (db) await store("delete");
  location.replace("./");
};
$("pause").onclick = async () => {
  if (loading) return;
  $("pause").disabled = true;
  if (paused) await pc.run();
  else await pc.stop();
  paused = !paused;
  $("power").classList.toggle("idle", paused);
  $("pauseText").textContent = paused ? "Resume" : "Pause";
  document.querySelector(".symbol").classList.toggle("play", paused);
  message(paused ? "PC paused" : "");
  $("pause").disabled = false;
  screenCanvas.focus();
};
function download(name, bytes) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([bytes]));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
$("image").onclick = async () =>
  download(hasWindows(disk) ? "windows31.img" : "msdos.img", await snapshot());
$("get").onclick = () => {
  const file = [...disk.files()].find((f) => f.name === $("list").value);
  if (file) download(file.name.split("\\").at(-1), disk.read(file));
};
function openPanel(id) {
  if (loading) return;
  pc.keyboard_set_enabled(false);
  $(id).showModal();
}
$("machine").onclick = () => openPanel("machinePanel");
$("help").onclick = () => openPanel("helpPanel");
$("files").onclick = () => {
  if (loading) return;
  const files = [...disk.files()];
  const rank = (f) =>
    /\.(TXT|WRI|CAL|CRD|PRN|TRM|REC)$/i.test(f.name) ? 0 : 1;
  files.sort((a, b) => rank(a) - rank(b) || a.name.localeCompare(b.name));
  $("list").replaceChildren(
    ...files.map((f) => new Option("C:\\" + f.name, f.name)),
  );
  $("list").selectedIndex = 0;
  openPanel("filePanel");
};
for (const button of document.querySelectorAll("[data-dismiss]"))
  button.onclick = () => button.closest("dialog").close();
for (const dialog of document.querySelectorAll("dialog"))
  dialog.onclose = () => {
    pc?.keyboard_set_enabled(true);
    screenCanvas.focus();
  };
$("full").hidden = !document.fullscreenEnabled;
$("full").onclick = async () => {
  await $("monitor").requestFullscreen();
  screenCanvas.focus();
};
function shortcut(code) {
  if (loading || paused) return;
  screenCanvas.focus();
  pc.keyboard_send_scancodes([56, code, code | 128, 184], 55);
}
$("switch").onclick = () => shortcut(15);
$("close").onclick = () => shortcut(62);
screenCanvas.addEventListener("pointerdown", () => {
  if (!paused) pc?.speaker_adapter?.audio_context?.resume();
});
const buttons = [false, false, false];
// The original PS/2 driver consumes signed relative movement. Queue short
// packets and mouse transitions so rapid double clicks survive emulation.
let x = 320,
  y = 240,
  busy = false;
const events = [];
function move(px, py) {
  const last = events.at(-1);
  if (last?.move && !last.fixed) {
    last.x = px;
    last.y = py;
  } else events.push({ move: true, x: px, y: py });
  pump();
}
function pump() {
  if (busy || !events.length) return;
  busy = true;
  const e = events[0];
  if (e.move) {
    const dx = Math.max(-105, Math.min(105, e.x - x));
    const dy = Math.max(-105, Math.min(105, e.y - y));
    if (dx || dy) {
      pc.bus.send("mouse-delta", [dx, -dy]);
    }
    x += dx;
    y += dy;
    if (x === e.x && y === e.y) events.shift();
  } else {
    buttons[e.button] = e.down;
    pc.bus.send("mouse-click", buttons.slice());
    events.shift();
  }
  setTimeout(
    () => {
      busy = false;
      pump();
    },
    e.move ? 22 : 53,
  );
}
function pointer(e) {
  if (!ready || paused) return;
  const rect = screenCanvas.getBoundingClientRect();
  const px = Math.min(
    639,
    Math.max(0, Math.floor((640 * (e.clientX - rect.x)) / rect.width)),
  );
  const py = Math.min(
    479,
    Math.max(0, Math.floor((480 * (e.clientY - rect.y)) / rect.height)),
  );
  move(px, py);
  if (e.type === "pointermove") return;
  const down = e.type === "pointerdown";
  if (down) {
    screenCanvas.focus();
    screenCanvas.setPointerCapture(e.pointerId);
  }
  events.push({ button: e.button === 2 ? 2 : e.button === 1 ? 1 : 0, down });
  pump();
}
screenCanvas.onpointermove =
  screenCanvas.onpointerdown =
  screenCanvas.onpointerup =
    pointer;
screenCanvas.onpointercancel = () => {
  events.length = 0;
  buttons.fill(false);
  pc.bus.send("mouse-click", buttons.slice());
};
screenCanvas.oncontextmenu = (e) => e.preventDefault();
$("sync").onclick = () => {
  if (!ready || paused) return;
  screenCanvas.focus();
  x = 940;
  y = 735;
  events.push(
    { move: true, fixed: true, x: 0, y: 0 },
    { move: true, fixed: true, x: 320, y: 240 },
  );
  pump();
};
start().catch((e) => {
  message("PC startup failed. " + e.message);
  $("machine").onclick = () => $("machinePanel").showModal();
  $("restart").disabled = true;
  console.error(e);
});
