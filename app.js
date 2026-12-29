const instanceList = document.querySelector("#instance-list");
const errorMessage = document.querySelector("#error-message");
const refreshButton = document.querySelector("#refresh-button");
const totalCount = document.querySelector("#total-count");
const visibleCount = document.querySelector("#visible-count");
const hiddenCount = document.querySelector("#hidden-count");

let refreshing = false;

function showError(message) {
    errorMessage.textContent = message;
    errorMessage.hidden = false;
}

function renderPlayers(players) {
    totalCount.textContent = String(players.length);
    visibleCount.textContent = String(players.filter(player => player.visible === true).length);
    hiddenCount.textContent = String(players.filter(player => player.visible === false).length);

    if (players.length === 0) {
        instanceList.replaceChildren();
        const empty = document.createElement("div");
        empty.className = "empty-card";
        const title = document.createElement("strong");
        title.textContent = "ยังไม่พบ Roblox Player";
        const detail = document.createElement("span");
        detail.textContent = "เปิด Roblox Player แล้วรายการจะแสดงที่นี่โดยอัตโนมัติ";
        empty.append(title, detail);
        instanceList.append(empty);
        return;
    }

    const cards = players.map(player => {
        const card = document.createElement("article");
        card.className = "instance-card";

        const main = document.createElement("div");
        main.className = "instance-main";
        const icon = document.createElement("div");
        icon.className = "instance-icon";
        icon.setAttribute("aria-hidden", "true");
        icon.textContent = "◈";

        const meta = document.createElement("div");
        meta.className = "instance-meta";
        const title = document.createElement("div");
        title.className = "instance-title";
        title.textContent = player.title;
        const details = document.createElement("div");
        details.className = "instance-details";
        const pid = document.createElement("span");
        pid.className = "pid";
        pid.textContent = `PID ${player.pid}`;
        const state = document.createElement("span");
        state.className = "instance-state";
        const dot = document.createElement("span");
        dot.className = "state-dot";
        const stateText = document.createElement("span");
        if (player.visible === null) {
            state.classList.add("starting");
            stateText.textContent = "กำลังเริ่มหน้าต่าง";
        } else if (player.visible) {
            stateText.textContent = "แสดงอยู่";
        } else {
            state.classList.add("hidden");
            stateText.textContent = "ซ่อนอยู่";
        }
        state.append(dot, stateText);
        details.append(pid, state);
        meta.append(title, details);
        main.append(icon, meta);

        const actions = document.createElement("div");
        actions.className = "instance-actions";
        const button = document.createElement("button");
        button.type = "button";
        button.className = `visibility-button${player.visible === false ? " show" : ""}`;
        button.textContent = player.visible === false ? "แสดงหน้าต่าง" : "ซ่อนหน้าต่าง";
        button.disabled = player.visible === null;
        button.addEventListener("click", () => changeVisibility(player.pid, !player.visible, button));
        actions.append(button);

        card.append(main, actions);
        return card;
    });
    instanceList.replaceChildren(...cards);
}

async function refreshPlayers() {
    if (refreshing) return;
    refreshing = true;
    refreshButton.disabled = true;
    try {
        const response = await fetch("/api/players", { cache: "no-store" });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
        errorMessage.hidden = true;
        renderPlayers(data.players);
    } catch (error) {
        showError(`โหลดรายการ Roblox Player ไม่สำเร็จ: ${error.message}`);
    } finally {
        refreshing = false;
        refreshButton.disabled = false;
    }
}

async function changeVisibility(pid, visible, button) {
    button.disabled = true;
    button.textContent = visible ? "กำลังซ่อน..." : "กำลังแสดง...";
    try {
        const response = await fetch(`/api/players/${pid}/visibility`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ visible })
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
        await refreshPlayers();
    } catch (error) {
        showError(`ควบคุม PID ${pid} ไม่สำเร็จ: ${error.message}`);
        await refreshPlayers();
    }
}

refreshButton.addEventListener("click", refreshPlayers);
refreshPlayers();
window.setInterval(refreshPlayers, 2500);
