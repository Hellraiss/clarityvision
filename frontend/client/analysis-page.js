
import { createAnalysisApi } from "./analysis-api.js";

export function initAnalysisPage(ctx) {
  const { token, user } = ctx || {};

  

  const elUserName = document.getElementById("userName");
  const elLogout = document.getElementById("btnLogout");

  const elFile = document.getElementById("file");
  const elRun = document.getElementById("btnRun");
  const elStop = document.getElementById("btnStop");

  const elThMode = document.getElementById("thMode");

  const elStatus = document.getElementById("status");
  const elProgressBar = document.getElementById("progressBar");

  const elCanvas = document.getElementById("canvas");
  const elFrameInfo = document.getElementById("frameInfo");

  const elFrameModal = document.getElementById("frameModal");
  const elFrameModalImg = document.getElementById("frameModalImg");
  const elFrameModalClose = document.getElementById("frameModalClose");

  const elKSharp = document.getElementById("kSharp");
  const elKBlur = document.getElementById("kBlur");
  const elKCount = document.getElementById("kCount");

  const elTable = document.getElementById("tbl");
  const elTbody = elTable ? elTable.querySelector("tbody") : null;

  const elBtnCsv = document.getElementById("btnCsv");
  const elBtnJson = document.getElementById("btnJson");

  

  if (elUserName && user && user.login) {
    elUserName.textContent = user.login;
  }

if (elLogout && window.ClarityAuth && typeof window.ClarityAuth.logoutUser === "function") {
  elLogout.addEventListener("click", () => {
    window.ClarityAuth.logoutUser();
  });
}

  const api = createAnalysisApi(token);

  

  let currentJobId = null;
  let pollTimer = null;
  let framesCache = [];
  let selectedFrameIndex = null;

  
  let sensitivityCode = 2;

  if (elThMode) {
    const activeBtn = elThMode.querySelector(".segmented__btn--active");
    if (activeBtn) {
      const code = Number(activeBtn.getAttribute("data-code") || "2");
      if (code === 1 || code === 2 || code === 3) {
        sensitivityCode = code;
      }
    }
  }

  

  function setStatus(text) {
    if (elStatus) elStatus.textContent = text;
  }

  function setProgress(percent0to100) {
    const v = Math.max(0, Math.min(100, Number(percent0to100) || 0));
    if (elProgressBar) {
      elProgressBar.style.width = `${v}%`;
    }
  }

  function clearCanvas() {
    if (!elCanvas) return;
    elCanvas.innerHTML = '<div class="muted">Здесь будет кадр видео</div>';
  }

  function ensureCanvasImg() {
    if (!elCanvas) return null;
    let img = elCanvas.querySelector("img");
    if (!img) {
      img = document.createElement("img");
      img.alt = "Кадр видео";
      img.style.maxWidth = "100%";
      img.style.maxHeight = "100%";
      img.style.display = "block";
      elCanvas.innerHTML = "";
      elCanvas.appendChild(img);
    }
    return img;
  }

  function formatMs(ms) {
    if (ms == null || Number.isNaN(ms)) return "- мс";
    return `${ms} мс`;
  }

  function updateFrameInfo(idx, tsMs) {
    if (!elFrameInfo) return;
    if (idx == null || tsMs == null) {
      elFrameInfo.textContent = "Кадр: - | Время: - мс";
      return;
    }
    elFrameInfo.textContent = `Кадр: ${idx} | Время: ${formatMs(tsMs)}`;
  }

  function labelToRu(label) {
    if (!label) return "";
    const v = String(label).toLowerCase();
    if (v === "sharp") return "Чёткий";
    if (v === "blur" || v === "blurry") return "Размытый";
    return label;
  }

  function recalcStatsFromStatus(st) {
    if (!st) return;
    if (elKSharp) {
      const p = Number(st.sharp_percent || 0).toFixed(1).replace(/\.0$/, "");
      elKSharp.textContent = `${p}%`;
    }
    if (elKBlur) {
      const p = Number(st.blur_percent || 0).toFixed(1).replace(/\.0$/, "");
      elKBlur.textContent = `${p}%`;
    }
    if (elKCount) {
      elKCount.textContent = String(st.processed_frames || 0);
    }
  }

  function clearTable() {
    if (!elTbody) return;
    elTbody.innerHTML = "";
  }

  function renderTableRows(frames) {
    if (!elTbody) return;
    elTbody.innerHTML = "";
    frames.forEach((f) => {
      const tr = document.createElement("tr");
      tr.classList.add("frame-row");
      tr.dataset.index = String(f.index);

      if (selectedFrameIndex === f.index) {
        tr.classList.add("frame-row--selected");
      }

      const tdIdx = document.createElement("td");
      tdIdx.textContent = String(f.index);

      const tdTs = document.createElement("td");
      tdTs.textContent = String(f.timestamp_ms);

      const tdScore = document.createElement("td");
      tdScore.textContent = Number(f.score || 0).toFixed(1);

      const tdLabel = document.createElement("td");
      const pill = document.createElement("span");
      pill.className = "label-pill";
      const label = String(f.label || "").toLowerCase();
      if (label === "sharp") {
        pill.classList.add("label-pill--sharp");
      } else if (label === "blur" || label === "blurry") {
        pill.classList.add("label-pill--blur");
      }
      pill.textContent = labelToRu(label);
      tdLabel.appendChild(pill);

      tr.appendChild(tdIdx);
      tr.appendChild(tdTs);
      tr.appendChild(tdScore);
      tr.appendChild(tdLabel);

      tr.addEventListener("click", () => {
        selectedFrameIndex = f.index;
        renderTableRows(framesCache);
        showFrameByIndex(f.index, f.timestamp_ms);
        window.scrollTo({ top: 0, behavior: "smooth" });
      });

      elTbody.appendChild(tr);
    });
  }

  function showFrameByIndex(idx, tsMs) {
    if (!currentJobId) return;
    const img = ensureCanvasImg();
    if (!img) return;
    img.src = api.frameUrl(currentJobId, idx);
    updateFrameInfo(idx, tsMs);
  }

  async function refreshFrames() {
    if (!currentJobId) return;
    try {
      const frames = await api.getFrames(currentJobId);
      framesCache = Array.isArray(frames) ? frames : [];
      renderTableRows(framesCache);
    } catch (e) {
      console.warn("getFrames error", e);
    }
  }

  function stopPolling() {
    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }

  async function pollStatus() {
    if (!currentJobId) return;
    try {
      const st = await api.getStatus(currentJobId);
      setProgress(st.progress || 0);
      recalcStatsFromStatus(st);

      const humanStatus = (() => {
        const s = st.status || "";
        if (s === "queued") return "Задача в очереди...";
        if (s === "running") return "Анализ выполняется...";
        if (s === "done") return "Анализ завершён";
        if (s === "stopped") return "Анализ остановлен";
        if (s === "error")
          return st.error ? `Ошибка: ${st.error}` : "Ошибка анализа";
        return s;
      })();
      setStatus(humanStatus);

      if (st.current_frame_index != null) {
        showFrameByIndex(st.current_frame_index, st.current_time_ms);
      }

      if (
        st.status === "done" ||
        st.status === "stopped" ||
        st.status === "error"
      ) {
        stopPolling();
        if (elRun) elRun.disabled = false;
        if (elStop) elStop.disabled = true;
      }

      await refreshFrames();
    } catch (e) {
      console.warn("pollStatus error", e);
    }
  }

  function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  

  
  if (elThMode) {
    const buttons = elThMode.querySelectorAll(".segmented__btn");
    buttons.forEach((btn) => {
      btn.addEventListener("click", () => {
        buttons.forEach((b) => b.classList.remove("segmented__btn--active"));
        btn.classList.add("segmented__btn--active");
        const code = Number(btn.getAttribute("data-code") || "2");
        sensitivityCode = code === 1 || code === 2 || code === 3 ? code : 2;
      });
    });
  }

  
  if (elRun) {
    elRun.addEventListener("click", async () => {
      if (!elFile || !elFile.files || elFile.files.length === 0) {
        setStatus("Выберите видео или изображения для анализа");
        return;
      }

      try {
        if (elRun) elRun.disabled = true;
        if (elStop) elStop.disabled = false;
        setStatus("Запуск анализа...");

        currentJobId = null;
        framesCache = [];
        selectedFrameIndex = null;
        clearTable();
        setProgress(0);
        clearCanvas();
        recalcStatsFromStatus({
          sharp_percent: 0,
          blur_percent: 0,
          processed_frames: 0,
        });
        updateFrameInfo(null, null);

        const files = Array.from(elFile.files);
        const res = await api.startAnalysis(sensitivityCode, files);
        if (!res || !res.job_id) {
          throw new Error("Некорректный ответ сервера при запуске анализа");
        }
        currentJobId = res.job_id;
        setStatus(`Анализ запущен (ID: ${currentJobId})`);

        stopPolling();
        pollTimer = setInterval(pollStatus, 800);
        await pollStatus();
      } catch (e) {
        console.error("startAnalysis error", e);
        setStatus(
          "Ошибка запуска анализа: " +
            (e && e.message ? e.message : String(e))
        );
        if (elRun) elRun.disabled = false;
        if (elStop) elStop.disabled = true;
      }
    });
  }

  
  if (elStop) {
    elStop.addEventListener("click", async () => {
      if (!currentJobId) return;
      try {
        await api.stopAnalysis(currentJobId);
        setStatus("Остановка анализа...");
      } catch (e) {
        console.warn("stopAnalysis error", e);
      } finally {
        stopPolling();
        if (elStop) elStop.disabled = true;
        if (elRun) elRun.disabled = false;
      }
    });
  }

  
  if (elFrameModal && elFrameModalImg && elFrameModalClose) {
    const closeModal = () => {
      elFrameModal.classList.remove("is-open");
      elFrameModalImg.src = "";
    };
    elFrameModalClose.addEventListener("click", closeModal);
    elFrameModal.addEventListener("click", (e) => {
      if (e.target === elFrameModal) {
        closeModal();
      }
    });

    if (elCanvas) {
      elCanvas.addEventListener("click", () => {
        if (!currentJobId || selectedFrameIndex == null) return;
        elFrameModalImg.src = api.frameUrl(currentJobId, selectedFrameIndex);
        elFrameModal.classList.add("is-open");
      });
    }
  }

  
  if (elBtnCsv) {
    elBtnCsv.addEventListener("click", async () => {
      if (!currentJobId) return;
      try {
        const blob = await api.exportCsv(currentJobId);
        downloadBlob(blob, `frames_${currentJobId}.csv`);
      } catch (e) {
        console.warn("exportCsv error", e);
      }
    });
  }

  
  if (elBtnJson) {
    elBtnJson.addEventListener("click", async () => {
      if (!currentJobId) return;
      try {
        const blob = await api.exportJson(currentJobId);
        downloadBlob(blob, `frames_${currentJobId}.json`);
      } catch (e) {
        console.warn("exportJson error", e);
      }
    });
  }

  
  setProgress(0);
  clearCanvas();
  setStatus("Готово к запуску");
  updateFrameInfo(null, null);
  if (elStop) elStop.disabled = true;
}
