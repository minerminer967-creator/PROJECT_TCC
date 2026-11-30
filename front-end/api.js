// =====================================
// api.js - comunicação com o back-end Flask
// Incluir ANTES de qualquer script da página: <script src="api.js"></script>
// =====================================
const API = "http://127.0.0.1:5000/api";

function getToken() { return sessionStorage.getItem("token"); }

function salvarSessao(dados) {
  sessionStorage.setItem("token", dados.access_token);
  sessionStorage.setItem("nomeUsuario", dados.nome);
  sessionStorage.setItem("perfil", dados.perfil);
}

function sair() {
  sessionStorage.clear();
  window.location.href = "login.html";
}

// Chame no topo de toda página protegida
function exigirLogin() {
  if (!getToken()) window.location.href = "login.html";
}

// fetch com token + tratamento de erro. Devolve o JSON ou lança Error(mensagem).
async function api(caminho, { metodo = "GET", corpo } = {}) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers["Authorization"] = "Bearer " + token;

  let resposta;
  try {
    resposta = await fetch(API + caminho, {
      method: metodo,
      headers,
      body: corpo !== undefined ? JSON.stringify(corpo) : undefined
    });
  } catch (e) {
    throw new Error("Não foi possível conectar ao servidor. O back-end está rodando?");
  }

  let dados = null;
  try { dados = await resposta.json(); } catch (e) { /* resposta sem corpo */ }

  if (resposta.status === 401 && token) {   // token expirado/inválido
    sair();
    throw new Error("Sessão expirada. Faça login novamente.");
  }
  if (!resposta.ok) {
    throw new Error((dados && (dados.erro || dados.msg || dados.message)) || "Erro " + resposta.status);
  }
  return dados;
}

function moeda(valor) {
  return Number(valor || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

function escaparHTML(valor) {
  return String(valor ?? "").replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
  })[c]);
}
