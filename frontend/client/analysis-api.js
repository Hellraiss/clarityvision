

const API_BASE = "http://127.0.0.1:8000";

export function createAnalysisApi(token) {
  function authHeaders(extra = {}) {
    const h = { ...extra };
    if (token) {
      h["Authorization"] = `Bearer ${token}`;
    }
    return h;
  }

  
  
  async function startAnalysis(threshold, files) {
    if (!files || !files.length) {
      throw new Error("Файлы не выбраны");
    }

    const formData = new FormData();
    formData.append("threshold", String(threshold));
    for (const f of files) {
      formData.append("files", f);
    }

    const resp = await fetch(`${API_BASE}/analysis/start`, {
      method: "POST",
      headers: authHeaders(), 
      body: formData,
    });

    if (!resp.ok) {
      let msg = "";
      try {
        const data = await resp.json();
        msg = data.detail || JSON.stringify(data);
      } catch (_) {
        msg = await resp.text();
      }
      throw new Error(msg || `HTTP ${resp.status}`);
    }

    
    return await resp.json();
  }

  
  async function stopAnalysis(jobId) {
    const resp = await fetch(
      `${API_BASE}/analysis/${encodeURIComponent(jobId)}/stop`,
      {
        method: "POST",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({}),
      }
    );

    if (!resp.ok) {
      let msg = "";
      try {
        const data = await resp.json();
        msg = data.detail || JSON.stringify(data);
      } catch (_) {
        msg = await resp.text();
      }
      throw new Error(msg || `HTTP ${resp.status}`);
    }

    return await resp.json().catch(() => ({}));
  }

  
  async function getStatus(jobId) {
    const resp = await fetch(
      `${API_BASE}/analysis/${encodeURIComponent(jobId)}/status`,
      {
        headers: authHeaders(),
      }
    );

    if (!resp.ok) {
      let msg = "";
      try {
        const data = await resp.json();
        msg = data.detail || JSON.stringify(data);
      } catch (_) {
        msg = await resp.text();
      }
      throw new Error(msg || `HTTP ${resp.status}`);
    }

    return await resp.json();
  }

  
  async function getFrames(jobId) {
    const resp = await fetch(
      `${API_BASE}/analysis/${encodeURIComponent(jobId)}/frames`,
      {
        headers: authHeaders(),
      }
    );

    if (!resp.ok) {
      let msg = "";
      try {
        const data = await resp.json();
        msg = data.detail || JSON.stringify(data);
      } catch (_) {
        msg = await resp.text();
      }
      throw new Error(msg || `HTTP ${resp.status}`);
    }

    return await resp.json();
  }

  
  function frameUrl(jobId, frameIndex) {
    if (!token) {
      return `${API_BASE}/analysis/${encodeURIComponent(
        jobId
      )}/frame/${frameIndex}`;
    }
    return `${API_BASE}/analysis/${encodeURIComponent(
      jobId
    )}/frame/${frameIndex}?token=${encodeURIComponent(token)}`;
  }

  
  async function exportCsv(jobId) {
    const resp = await fetch(
      `${API_BASE}/analysis/${encodeURIComponent(jobId)}/export/csv`,
      {
        headers: authHeaders(),
      }
    );

    if (!resp.ok) {
      let msg = "";
      try {
        const data = await resp.json();
        msg = data.detail || JSON.stringify(data);
      } catch (_) {
        msg = await resp.text();
      }
      throw new Error(msg || `HTTP ${resp.status}`);
    }

    const blob = await resp.blob();
    return blob;
  }

  
  async function exportJson(jobId) {
    const resp = await fetch(
      `${API_BASE}/analysis/${encodeURIComponent(jobId)}/export/json`,
      {
        headers: authHeaders(),
      }
    );

    if (!resp.ok) {
      let msg = "";
      try {
        const data = await resp.json();
        msg = data.detail || JSON.stringify(data);
      } catch (_) {
        msg = await resp.text();
      }
      throw new Error(msg || `HTTP ${resp.status}`);
    }

    const blob = await resp.blob();
    return blob;
  }

  return {
    startAnalysis,
    stopAnalysis,
    getStatus,
    getFrames,
    frameUrl,
    exportCsv,
    exportJson,
  };
}
