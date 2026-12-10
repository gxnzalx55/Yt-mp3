const YT_HOSTS = ["youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"];

const $ = id => document.getElementById(id);
const STATUS_TEXT = {
  queued: "En cola…",
  downloading: "Descargando",
  processing: "Convirtiendo…",
  done: "Completado",
  error: "Error",
};

function isVideoUrl(raw) {
  try {
    const u = new URL(raw);
    if (!YT_HOSTS.includes(u.hostname)) return false;
    return u.hostname === "youtu.be" || u.searchParams.has("v") || u.pathname.startsWith("/shorts/");
  } catch {
    return false;
  }
}

function cleanUrl(raw) {
  // Quita la lista de reproducción para descargar solo este vídeo
  const u = new URL(raw);
  u.searchParams.delete("list");
  u.searchParams.delete("index");
  return u.toString();
}

async function init() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

  if (!tab || !isVideoUrl(tab.url)) {
    $("video").hidden = true;
    $("not-youtube").hidden = false;
  } else {
    const title = (tab.title || "").replace(/^\(\d+\)\s*/, "").replace(/ - YouTube( Music)?$/, "");
    $("title").textContent = title;

    for (const btn of document.querySelectorAll("button[data-format]")) {
      btn.addEventListener("click", async () => {
        $("error").hidden = true;
        setButtons(true);
        const res = await chrome.runtime.sendMessage({
          type: "start", url: cleanUrl(tab.url), format: btn.dataset.format, title,
        });
        setButtons(false);
        if (res?.error) showError(res.error);
      });
    }
  }

  $("options").addEventListener("click", e => { e.preventDefault(); chrome.runtime.openOptionsPage(); });
  $("clear").addEventListener("click", e => { e.preventDefault(); chrome.runtime.sendMessage({ type: "clear" }); });

  const { jobs } = await chrome.storage.session.get("jobs");
  renderJobs(jobs || {});
  chrome.storage.session.onChanged.addListener(changes => {
    if (changes.jobs) renderJobs(changes.jobs.newValue || {});
  });
}

function setButtons(disabled) {
  document.querySelectorAll("button[data-format]").forEach(b => (b.disabled = disabled));
}

function showError(msg) {
  $("error").textContent = msg;
  $("error").hidden = false;
}

function renderJobs(jobs) {
  const list = $("jobs");
  list.replaceChildren();
  const entries = Object.values(jobs).reverse();
  for (const j of entries) {
    const li = document.createElement("li");
    li.className = j.status;

    const name = document.createElement("div");
    name.className = "job-title";
    name.textContent = `${(j.format || "").toUpperCase()} · ${j.title || "Vídeo"}`;

    const bar = document.createElement("div");
    bar.className = "bar";
    const fill = document.createElement("div");
    fill.className = "fill";
    const pct = j.status === "done" ? 100 : j.progress;
    if (pct != null) fill.style.width = `${pct}%`;
    else { fill.style.width = "100%"; fill.classList.add("busy"); }
    bar.append(fill);

    const status = document.createElement("div");
    status.className = "job-status";
    let text = STATUS_TEXT[j.status] || j.status;
    if (j.status === "downloading" && j.progress != null) text += ` ${j.progress}%`;
    if (j.status === "error" && j.error) text = j.error;
    status.textContent = text;

    li.append(name);
    if (j.status !== "error") li.append(bar);
    li.append(status);
    list.append(li);
  }
  $("clear").hidden = !entries.some(j => ["done", "error"].includes(j.status));
}

init();
