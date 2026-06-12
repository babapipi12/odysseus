/**
 * Computer Use — frontend approval UI
 * Manages session lifecycle, SSE event stream, and the approve/deny gate.
 */

let _cuSessionId = null;
let _cuPendingAction = null;
let _cuEventSource = null;

// ── Panel toggle ──────────────────────────────────────────────────────────────

function openComputerUse() {
    document.getElementById("computer-use-panel").style.display = "flex";
}

function closeComputerUse() {
    document.getElementById("computer-use-panel").style.display = "none";
    if (_cuEventSource) _cuEventSource.close();
}

// ── Session start ─────────────────────────────────────────────────────────────

async function startComputerUseTask() {
    const taskEl = document.getElementById("cu-task");
    const task = taskEl ? taskEl.value.trim() : "";
    if (!task) return;

    cuLog("🚀 Starting task: " + task);

    const res = await fetch("/api/computer-use/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ task }),
    });
    if (!res.ok) {
        cuLog("❌ Failed to start session: " + res.statusText);
        return;
    }
    const data = await res.json();
    _cuSessionId = data.session_id;

    document.getElementById("cu-task-input").style.display = "none";
    document.getElementById("cu-session").style.display = "block";
    document.getElementById("cu-action-marker").style.display = "none";
    document.getElementById("cu-approval-card").style.display = "none";

    cuLog("📡 Session started: " + _cuSessionId);
    cuTriggerNextStep();
}

// ── SSE step loop ─────────────────────────────────────────────────────────────

function cuTriggerNextStep() {
    if (!_cuSessionId) return;
    if (_cuEventSource) _cuEventSource.close();

    _cuEventSource = new EventSource("/api/computer-use/stream/" + _cuSessionId);

    _cuEventSource.onmessage = (e) => {
        try {
            const event = JSON.parse(e.data);
            cuHandleEvent(event);
        } catch (err) {
            cuLog("❌ Parse error: " + err);
        }
    };

    _cuEventSource.onerror = () => {
        _cuEventSource.close();
    };
}

// ── Event handler ─────────────────────────────────────────────────────────────

function cuHandleEvent(event) {
    if (event.event === "screenshot_taken") {
        cuLog("📸 Screenshot captured");
    } else if (event.event === "approval_required") {
        _cuPendingAction = event;
        cuShowApprovalCard(event);
        if (_cuEventSource) _cuEventSource.close();
    } else if (event.event === "task_complete") {
        cuLog("✅ " + (event.description || "Task complete"));
        cuResetSession();
    } else if (event.event === "error") {
        cuLog("❌ Error: " + (event.message || "unknown error"));
        cuResetSession();
    }
}

// ── Approval card ─────────────────────────────────────────────────────────────

function cuShowApprovalCard(event) {
    const img = document.getElementById("cu-screenshot");
    if (img && event.screenshot_b64) {
        img.src = "data:image/png;base64," + event.screenshot_b64;
        img.onload = () => cuPositionMarker(event, img);
    }

    const desc = document.getElementById("cu-action-description");
    if (desc) {
        const warn = event.destructive_warning ? " ⚠️ DESTRUCTIVE ACTION" : "";
        desc.textContent = "Claude wants to: " + (event.description || "perform an action") + warn;
        desc.style.color = event.destructive_warning ? "#e74c3c" : "";
    }

    const card = document.getElementById("cu-approval-card");
    if (card) card.style.display = "block";

    cuLog("⏳ Waiting for your approval: " + (event.description || "action"));
}

function cuPositionMarker(event, img) {
    const marker = document.getElementById("cu-action-marker");
    if (!marker) return;
    const action = event.action || {};
    if (action.x != null && action.y != null) {
        const scaleX = img.clientWidth / (event.screenshot_width || img.naturalWidth);
        const scaleY = img.clientHeight / (event.screenshot_height || img.naturalHeight);
        marker.style.left = (action.x * scaleX) + "px";
        marker.style.top = (action.y * scaleY) + "px";
        marker.style.display = "block";
    }
}

// ── Approve / Deny ────────────────────────────────────────────────────────────

async function cuApproveAction(approved) {
    if (!_cuSessionId) return;

    const card = document.getElementById("cu-approval-card");
    if (card) card.style.display = "none";
    const marker = document.getElementById("cu-action-marker");
    if (marker) marker.style.display = "none";

    const body = { approved };
    const res = await fetch("/api/computer-use/approve/" + _cuSessionId, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
    });

    if (!res.ok) {
        cuLog("❌ Approval request failed: " + res.statusText);
        return;
    }

    const data = await res.json();
    if (approved) {
        cuLog("✅ Executed: " + (_cuPendingAction ? _cuPendingAction.description : "action"));
    } else {
        cuLog("🚫 Denied: " + (_cuPendingAction ? _cuPendingAction.description : "action"));
    }

    _cuPendingAction = null;

    // Trigger next step automatically
    if (_cuSessionId) {
        setTimeout(cuTriggerNextStep, 500);
    }
}

// ── Stop session ──────────────────────────────────────────────────────────────

async function cuStopSession() {
    if (_cuEventSource) _cuEventSource.close();
    if (_cuSessionId) {
        await fetch("/api/computer-use/stop/" + _cuSessionId, { method: "DELETE" }).catch(() => {});
    }
    cuLog("⏹️ Session stopped");
    cuResetSession();
}

function cuResetSession() {
    _cuSessionId = null;
    _cuPendingAction = null;
    const taskInput = document.getElementById("cu-task-input");
    const session = document.getElementById("cu-session");
    const taskEl = document.getElementById("cu-task");
    if (taskInput) taskInput.style.display = "block";
    if (session) session.style.display = "none";
    if (taskEl) taskEl.value = "";
}

// ── Log ───────────────────────────────────────────────────────────────────────

function cuLog(message) {
    const log = document.getElementById("cu-log");
    if (!log) return;
    const entry = document.createElement("div");
    entry.className = "cu-log-entry";
    entry.textContent = new Date().toLocaleTimeString() + " — " + message;
    log.prepend(entry);
}
