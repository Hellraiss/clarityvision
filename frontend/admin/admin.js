window.goto = function (id) {
  showPage(id);
};


let currentAdmin = null;


(function startAdmin() {
  function run() {
    initAdmin().catch((e) => {
      console.error("[admin.js] initAdmin failed:", e);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", run);
  } else {
    run();
  }
})();



async function initAdmin() {
  console.log("[admin.js] initAdmin start");

  if (!window.ClarityAuth || typeof ClarityAuth.requireAuth !== "function") {
    console.error("[admin.js] ClarityAuth.requireAuth not found, redirect to auth");
    window.location.href = "../auth/index.html";
    return;
  }

  let user;
  try {

    user = await ClarityAuth.requireAuth("admin");
    console.log("[admin.js] requireAuth result:", user);
    if (!user) {

      return;
    }
  } catch (e) {
    console.error("[admin.js] requireAuth error:", e);
    window.location.href = "../auth/index.html";
    return;
  }

  currentAdmin = user;


  const elName = document.getElementById("adminName");
  if (elName) {
    elName.textContent = currentAdmin.login || "Администратор";
  }


  const btnLogout = document.getElementById("btnLogoutAdmin");
  if (btnLogout) {
    btnLogout.addEventListener("click", () => {
      try {
        ClarityAuth.logoutUser();
      } catch (e) {
        console.error("[admin.js] logoutUser error:", e);
      }
      window.location.href = "../auth/index.html";
    });
  }

  setupNav();
  setupUsers();
  setupModels();

  showPage("dash");

  console.log("[admin.js] initAdmin done");
}



function setupNav() {
  const links = document.querySelectorAll("aside .nav a[data-page]");
  links.forEach((link) => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      const pageId = link.dataset.page;
      if (pageId) {
        showPage(pageId);
      }
    });
  });
}

function showPage(id) {
  console.log("[admin.js] showPage:", id);


  const pages = document.querySelectorAll(".page");
  pages.forEach((sec) => {
    if (sec.id === id) {
      sec.classList.remove("hidden");
    } else {
      sec.classList.add("hidden");
    }
  });

  
  const links = document.querySelectorAll("aside .nav a[data-page]");
  links.forEach((l) => {
    if (l.dataset.page === id) {
      l.classList.add("active");
    } else {
      l.classList.remove("active");
    }
  });


  if (id === "dash") {
    loadDashboard();
  }
  if (id === "models") {
    loadModels();
  }
  if (id === "users") {
    loadUsers();
  }

}



let dashboardLoading = false;

async function loadDashboard() {
  console.log("[admin.js] loadDashboard called");

  if (!window.AdminApi || typeof AdminApi.getDashboardStats !== "function") {
    console.error(
      "[admin.js] AdminApi.getDashboardStats not found. Did you include admin-api.js after auth-core.js?"
    );
    return;
  }

  if (dashboardLoading) {
    console.log("[admin.js] dashboard already loading, skip");
    return;
  }
  dashboardLoading = true;

  const elModel = document.getElementById("kModel");
  const elDone = document.getElementById("kDone");

  if (elModel) elModel.textContent = "Загрузка…";
  if (elDone) elDone.textContent = "…";

  try {
    const data = await AdminApi.getDashboardStats();
    console.log("[admin.js] dashboard data:", data);

    if (elModel) {
      elModel.textContent = data && data.active_model ? data.active_model : "Нет данных";
    }

    if (elDone) {
      const val =
        data && typeof data.frames_today === "number"
          ? data.frames_today.toLocaleString("ru-RU")
          : "0";
      elDone.textContent = val;
    }
  } catch (e) {
    console.error("[admin.js] loadDashboard error:", e);
    if (elModel) elModel.textContent = "Ошибка";
    if (elDone) elDone.textContent = "-";
  } finally {
    dashboardLoading = false;
  }
}



let usersLoading = false;

function setupUsers() {
  const btnAddUser = document.getElementById("btnAddUser");
  if (!btnAddUser) return;

  btnAddUser.addEventListener("click", async () => {
    if (!window.AdminApi || typeof AdminApi.createUser !== "function") {
      console.error("[admin.js] AdminApi.createUser not found");
      return;
    }

    const loginEl = document.getElementById("uLogin");
    const passEl = document.getElementById("uPass");
    const roleEl = document.getElementById("uRole");

    const login = loginEl ? loginEl.value.trim() : "";
    const password = passEl ? passEl.value.trim() : "";
    const role = roleEl ? roleEl.value : "client";

    if (!login || !password) {
      alert("Введите логин и пароль");
      return;
    }

    try {
      btnAddUser.disabled = true;
      await AdminApi.createUser(login, password, role);
      if (loginEl) loginEl.value = "";
      if (passEl) passEl.value = "";
      if (roleEl) roleEl.value = "client";
      await loadUsers();
    } catch (e) {
      console.error("createUser error", e);
      alert(e && e.message ? e.message : "Не удалось создать пользователя");
    } finally {
      btnAddUser.disabled = false;
    }
  });
}

async function loadUsers() {
  if (!window.AdminApi || typeof AdminApi.listUsers !== "function") {
    console.error("[admin.js] AdminApi.listUsers not found");
    return;
  }
  if (usersLoading) return;
  usersLoading = true;

  const tbody = document.querySelector("#tblUsers tbody");
  if (tbody) tbody.innerHTML = "";

  try {
    const users = await AdminApi.listUsers();
    renderUsersTable(users || []);
  } catch (e) {
    console.error("loadUsers error", e);
  } finally {
    usersLoading = false;
  }
}

function formatRole(role) {
  if (role === "admin") return "Администратор";
  if (role === "client") return "Пользователь";
  return role || "-";
}

function formatStatus(isActive) {
  return isActive ? "Активен" : "Заблокирован";
}

function renderUsersTable(users) {
  const tbody = document.querySelector("#tblUsers tbody");
  if (!tbody) return;
  tbody.innerHTML = "";

  users.forEach((u) => {
    const tr = document.createElement("tr");

    const tdLogin = document.createElement("td");
    tdLogin.textContent = u.login || "-";

    const tdRole = document.createElement("td");
    tdRole.textContent = formatRole(u.role);

    const tdStatus = document.createElement("td");
    tdStatus.textContent = formatStatus(u.is_active);

    const tdCreated = document.createElement("td");
    tdCreated.textContent = formatDate(u.created_at);

    const tdActions = document.createElement("td");
    const isSelf = currentAdmin && u && currentAdmin.id === u.id;

    const btnRole = document.createElement("button");
    btnRole.className = "btn";
    btnRole.type = "button";
    btnRole.textContent = u.role === "admin" ? "Сделать клиентом" : "Сделать админом";
    btnRole.disabled = isSelf;
    btnRole.addEventListener("click", async () => {
      try {
        const nextRole = u.role === "admin" ? "client" : "admin";
        await AdminApi.updateUserRole(u.id, nextRole);
        await loadUsers();
      } catch (e) {
        console.error("updateUserRole error", e);
        alert(e && e.message ? e.message : "Не удалось изменить роль");
      }
    });

    const btnStatus = document.createElement("button");
    btnStatus.className = "btn";
    btnStatus.type = "button";
    btnStatus.textContent = u.is_active ? "Заблокировать" : "Разблокировать";
    btnStatus.disabled = isSelf;
    btnStatus.addEventListener("click", async () => {
      try {
        await AdminApi.updateUserStatus(u.id, !u.is_active);
        await loadUsers();
      } catch (e) {
        console.error("updateUserStatus error", e);
        alert(e && e.message ? e.message : "Не удалось изменить статус");
      }
    });

    const btnDelete = document.createElement("button");
    btnDelete.className = "btn";
    btnDelete.type = "button";
    btnDelete.textContent = "Удалить";
    btnDelete.disabled = isSelf;
    btnDelete.addEventListener("click", async () => {
      const ok = window.confirm(`Удалить пользователя ${u.login || ""}?`);
      if (!ok) return;
      try {
        await AdminApi.deleteUser(u.id);
        await loadUsers();
      } catch (e) {
        console.error("deleteUser error", e);
        alert(e && e.message ? e.message : "Не удалось удалить пользователя");
      }
    });

    tdActions.appendChild(btnRole);
    tdActions.appendChild(btnStatus);
    tdActions.appendChild(btnDelete);

    tr.appendChild(tdLogin);
    tr.appendChild(tdRole);
    tr.appendChild(tdStatus);
    tr.appendChild(tdCreated);
    tr.appendChild(tdActions);

    tbody.appendChild(tr);
  });
}



let modelsLoading = false;
let pendingDeleteModel = null;
let deleteModal = null;
let deleteModalText = null;
let deleteModalCancel = null;
let deleteModalConfirm = null;

function setupModels() {
  deleteModal = document.getElementById("modelDeleteModal");
  deleteModalText = document.getElementById("modelDeleteText");
  deleteModalCancel = document.getElementById("modelDeleteCancel");
  deleteModalConfirm = document.getElementById("modelDeleteConfirm");

  if (deleteModal) {
    deleteModal.addEventListener("click", (e) => {
      if (e.target === deleteModal) {
        closeDeleteModal();
      }
    });
  }
  if (deleteModalCancel) {
    deleteModalCancel.addEventListener("click", closeDeleteModal);
  }
  if (deleteModalConfirm) {
    deleteModalConfirm.addEventListener("click", async () => {
      if (!pendingDeleteModel) return;
      try {
        deleteModalConfirm.disabled = true;
        await AdminApi.deleteModel(pendingDeleteModel.id);
        await loadModels();
        closeDeleteModal();
      } catch (e) {
        console.error("deleteModel error", e);
        alert(e && e.message ? e.message : "Ошибка удаления модели");
      } finally {
        deleteModalConfirm.disabled = false;
      }
    });
  }

  const btnUpload = document.getElementById("btnUpload");
  if (btnUpload) {
    btnUpload.addEventListener("click", async () => {
      const fileEl = document.getElementById("mdlFile");
      const versionEl = document.getElementById("mdlVersion");
      const file = fileEl && fileEl.files ? fileEl.files[0] : null;
      if (!file) {
        alert("Выберите файл модели");
        return;
      }
      try {
        btnUpload.disabled = true;
        const version = versionEl ? versionEl.value.trim() : "";
        await AdminApi.uploadModel(file, version || null);
        if (fileEl) fileEl.value = "";
        if (versionEl) versionEl.value = "";
        await loadModels();
      } catch (e) {
        console.error("uploadModel error", e);
        alert(e && e.message ? e.message : "Ошибка загрузки модели");
      } finally {
        btnUpload.disabled = false;
      }
    });
  }
}

function openDeleteModal(model) {
  pendingDeleteModel = model || null;
  if (deleteModalText) {
    const name = model && model.name ? model.name : "модель";
    deleteModalText.textContent = `Удалить ${name}? Действие нельзя отменить.`;
  }
  if (deleteModal) {
    deleteModal.classList.remove("hidden");
  }
}

function closeDeleteModal() {
  pendingDeleteModel = null;
  if (deleteModal) {
    deleteModal.classList.add("hidden");
  }
}

async function loadModels() {
  if (!window.AdminApi || typeof AdminApi.listModels !== "function") {
    console.error("[admin.js] AdminApi.listModels not found");
    return;
  }
  if (modelsLoading) return;
  modelsLoading = true;

  const scrollY = window.scrollY;
  const table = document.getElementById("tblModels");
  const prevHeight = table ? table.offsetHeight : 0;
  if (table && prevHeight) {
    table.style.minHeight = `${prevHeight}px`;
  }
  const tbody = document.querySelector("#tblModels tbody");
  if (tbody) tbody.innerHTML = "";

  try {
    const models = await AdminApi.listModels();
    renderModelsTable(models || []);
  } catch (e) {
    console.error("loadModels error", e);
  } finally {
    modelsLoading = false;
    window.requestAnimationFrame(() => {
      window.scrollTo(0, scrollY);
    });
    if (table) {
      table.style.minHeight = "";
    }
  }
}

function formatDate(value) {
  if (!value) return "-";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "-";
  return d.toLocaleString("ru-RU");
}

function renderModelsTable(models) {
  const tbody = document.querySelector("#tblModels tbody");
  if (!tbody) return;
  tbody.innerHTML = "";

  models.forEach((m) => {
    const tr = document.createElement("tr");

    const tdName = document.createElement("td");
    tdName.textContent = m.name || "-";

    const tdVer = document.createElement("td");
    tdVer.textContent = m.version || "-";

    const tdStatus = document.createElement("td");
    tdStatus.textContent = m.is_active ? "Активна" : "Не активна";

    const tdDate = document.createElement("td");
    tdDate.textContent = formatDate(m.uploaded_at);

    const tdActions = document.createElement("td");
    const btnToggle = document.createElement("button");
    btnToggle.className = "btn";
    btnToggle.type = "button";
    btnToggle.textContent = m.is_active ? "Выключить" : "Включить";
    btnToggle.addEventListener("click", async () => {
      try {
        if (m.is_active) {
          await AdminApi.deactivateModel(m.id);
        } else {
          await AdminApi.activateModel(m.id);
        }
        await loadModels();
      } catch (e) {
        console.error("toggle model error", e);
        alert(e && e.message ? e.message : "Ошибка изменения статуса");
      }
    });

    const btnDelete = document.createElement("button");
    btnDelete.className = "btn";
    btnDelete.type = "button";
    btnDelete.textContent = "Удалить";
    btnDelete.addEventListener("click", async () => {
      openDeleteModal(m);
    });

    tdActions.appendChild(btnToggle);
    tdActions.appendChild(btnDelete);

    tr.appendChild(tdName);
    tr.appendChild(tdVer);
    tr.appendChild(tdStatus);
    tr.appendChild(tdDate);
    tr.appendChild(tdActions);

    tbody.appendChild(tr);
  });
}
