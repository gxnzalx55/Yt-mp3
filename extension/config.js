// Servidor por defecto: la app Flask en local (python app.py)
const DEFAULT_SERVER = "http://localhost:5000";

async function getServer() {
  const { server } = await chrome.storage.sync.get("server");
  return (server || DEFAULT_SERVER).replace(/\/+$/, "");
}
