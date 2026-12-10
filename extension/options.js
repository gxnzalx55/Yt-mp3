const input = document.getElementById("server");
const msg = document.getElementById("msg");

getServer().then(s => (input.value = s));

document.getElementById("save").addEventListener("click", async () => {
  let url;
  try {
    url = new URL(input.value.trim());
    if (!["http:", "https:"].includes(url.protocol)) throw new Error();
  } catch {
    msg.textContent = "URL no válida.";
    return;
  }

  // Pide permiso para dominios que no están en host_permissions
  const origin = `${url.protocol}//${url.hostname}/*`;
  const granted = await chrome.permissions.request({ origins: [origin] }).catch(() => false);
  if (!granted && !(await chrome.permissions.contains({ origins: [origin] }))) {
    msg.textContent = "Sin permiso para acceder a ese servidor.";
    return;
  }

  const server = url.origin;
  await chrome.storage.sync.set({ server });
  input.value = server;
  msg.textContent = "Guardado.";
});
