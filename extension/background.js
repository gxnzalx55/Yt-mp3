importScripts("config.js");

// Estado de las descargas en curso, visible para el popup
// jobs: { [id]: { title, format, status, progress, error } }
async function getJobs() {
  const { jobs } = await chrome.storage.session.get("jobs");
  return jobs || {};
}

async function setJob(id, fields) {
  const jobs = await getJobs();
  jobs[id] = { ...jobs[id], ...fields };
  await chrome.storage.session.set({ jobs });
  updateBadge(jobs);
}

function updateBadge(jobs) {
  const active = Object.values(jobs).filter(j => !["done", "error"].includes(j.status));
  if (!active.length) {
    chrome.action.setBadgeText({ text: "" });
    return;
  }
  const j = active[0];
  const text = active.length > 1 ? String(active.length)
    : j.progress != null ? `${Math.floor(j.progress)}%` : "…";
  chrome.action.setBadgeBackgroundColor({ color: "#0066ff" });
  chrome.action.setBadgeText({ text });
}

const sleep = ms => new Promise(r => setTimeout(r, ms));

async function startDownload(url, format, tabTitle) {
  const server = await getServer();
  const body = new URLSearchParams({ url, format });
  let res;
  try {
    res = await fetch(`${server}/start`, { method: "POST", body });
  } catch {
    throw new Error(`No se pudo conectar con el servidor (${server}). ¿Está arrancado?`);
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Error del servidor (${res.status})`);

  const id = data.id;
  await setJob(id, { title: tabTitle, format, status: "queued", progress: null, error: null });
  poll(server, id); // sigue en segundo plano aunque se cierre el popup
  return id;
}

async function poll(server, id) {
  let failures = 0;
  while (true) {
    await sleep(1000);
    let job;
    try {
      const res = await fetch(`${server}/status/${id}`);
      job = await res.json();
      if (!res.ok) throw new Error(job.error || "Descarga no encontrada.");
      failures = 0;
    } catch (e) {
      if (++failures < 5) continue;
      await setJob(id, { status: "error", error: e.message || "Se perdió la conexión con el servidor." });
      return;
    }

    await setJob(id, {
      status: job.status,
      progress: job.progress,
      error: job.error,
      ...(job.title ? { title: job.title } : {}),
    });

    if (job.status === "error") return;
    if (job.status === "done") {
      chrome.downloads.download({ url: `${server}/download/${id}` });
      return;
    }
  }
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg.type === "start") {
    startDownload(msg.url, msg.format, msg.title)
      .then(id => sendResponse({ id }))
      .catch(e => sendResponse({ error: e.message || "No se pudo conectar con el servidor." }));
    return true; // respuesta asíncrona
  }
  if (msg.type === "clear") {
    getJobs().then(async jobs => {
      for (const [id, j] of Object.entries(jobs)) {
        if (["done", "error"].includes(j.status)) delete jobs[id];
      }
      await chrome.storage.session.set({ jobs });
      updateBadge(jobs);
      sendResponse({});
    });
    return true;
  }
});
