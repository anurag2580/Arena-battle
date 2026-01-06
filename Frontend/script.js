let socket;
const authMsg = document.getElementById("auth-msg");
const logOverlay = document.getElementById("log-overlay");

async function doRegister() {
  const u = document.getElementById("username").value;
  const p = document.getElementById("password").value;
  if (!u || !p) return;
  try {
    const res = await fetch("http://127.0.0.1:8000/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: u, password: p }),
    });
    if (res.ok) doLogin();
    else authMsg.innerText = "Username taken.";
  } catch (e) {
    authMsg.innerText = "Error.";
  }
}

async function doLogin() {
  const u = document.getElementById("username").value;
  const p = document.getElementById("password").value;
  try {
    const res = await fetch("http://127.0.0.1:8000/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: u, password: p }),
    });
    if (res.ok) {
      const data = await res.json();
      startGame(data.username);
    } else authMsg.innerText = "Invalid credentials.";
  } catch (e) {
    authMsg.innerText = "Server Error.";
  }
}

function startGame(username) {
  document.getElementById("login-screen").style.display = "none";
  document.getElementById("game-screen").style.display = "block";
  socket = io("http://127.0.0.1:8000", {
    auth: { username: username },
    transports: ["websocket"],
  });
  setupEvents();
}

function setupEvents() {
  const atkBtn = document.getElementById("atk-btn");
  const defBtn = document.getElementById("def-btn");

  socket.on("game_start", (data) => {
    logOverlay.innerText = "FIGHT!";
    setTimeout(() => (logOverlay.innerText = ""), 1500);
    updateVisuals(data.state);
  });

  socket.on("update_state", (state) => updateVisuals(state));

  socket.on(
    "game_over",
    (data) => (logOverlay.innerText = `${data.winner} WINS!`)
  );
  socket.on("game_reset", () => location.reload());

  const send = (type) => socket.emit("action", { type: type });

  atkBtn.addEventListener("mousedown", () => send("attack"));
  atkBtn.addEventListener("mouseup", () => send("stop"));
  atkBtn.addEventListener("mouseleave", () => send("stop"));

  defBtn.addEventListener("mousedown", () => send("defend"));
  defBtn.addEventListener("mouseup", () => send("stop"));
  defBtn.addEventListener("mouseleave", () => send("stop"));

  // Touch
  atkBtn.addEventListener("touchstart", (e) => {
    e.preventDefault();
    send("attack");
  });
  atkBtn.addEventListener("touchend", (e) => {
    e.preventDefault();
    send("stop");
  });
  defBtn.addEventListener("touchstart", (e) => {
    e.preventDefault();
    send("defend");
  });
  defBtn.addEventListener("touchend", (e) => {
    e.preventDefault();
    send("stop");
  });
}

function updateVisuals(state) {
  updatePlayer("p1", state.p1);
  updatePlayer("p2", state.p2);
}

function updatePlayer(pid, pState) {
  document.getElementById(`${pid}-name`).innerText = pState.username;
  document.getElementById(`${pid}-health`).style.width = pState.health + "%";

  const sprite = document.getElementById(`${pid}-sprite`);
  // Reset
  sprite.classList.remove("attacking", "blocking", "hit");

  // Note: We use IDs in CSS to differentiate Beam direction
  if (pState.status === "attacking") sprite.classList.add("attacking");
  else if (pState.status === "blocking") sprite.classList.add("blocking");
  else if (pState.status === "hit") sprite.classList.add("hit");
}
