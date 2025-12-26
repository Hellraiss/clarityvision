document.addEventListener("DOMContentLoaded", () => {
  initAuthTabs();
  initLoginForm();
  initRegisterForm();
  initForgotHandlers();
  autoRedirectIfAlreadyLogged();
});



async function autoRedirectIfAlreadyLogged() {
  if (!window.ClarityAuth || typeof ClarityAuth.fetchCurrentUser !== "function") {
    return;
  }
  try {
    const auth = ClarityAuth.getAuth && ClarityAuth.getAuth();
    if (!auth || !auth.token) return;

    const user = await ClarityAuth.fetchCurrentUser();
    if (user.role === "admin") {
      window.location.href = "../admin/index.html";
    } else {
      window.location.href = "../client/index.html";
    }
  } catch (e) {

    console.log("autoRedirectIfAlreadyLogged: not logged", e);
  }
}



function initAuthTabs() {
  const tabs = document.querySelectorAll(".auth-tab");
  const blocks = document.querySelectorAll(".auth-block");

  if (!tabs.length || !blocks.length) return;

  const activate = (targetSelector) => {
    blocks.forEach((b) => b.classList.remove("active"));

    const targetBlock = document.querySelector(targetSelector);
    if (targetBlock) {
      targetBlock.classList.add("active");
    }
  };

  tabs.forEach((tab) => {
    tab.addEventListener("click", (e) => {
      e.preventDefault();
      const target = tab.getAttribute("data-target");


      tabs.forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");


      if (target) {
        activate(target);
      }
    });
  });


  const loginTab = document.querySelector('.auth-tab[data-target="#block-login"]');
  if (loginTab) {
    loginTab.classList.add("active");
  }
  const loginBlock = document.querySelector("#block-login");
  if (loginBlock) {
    loginBlock.classList.add("active");
  }
}




function initLoginForm() {
  const formLogin = document.getElementById("formLogin");
  const authError = document.getElementById("authError");
  if (!formLogin) return;

  formLogin.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (authError) {
      authError.textContent = "";
      authError.style.display = "none";
    }

    const loginInput = document.getElementById("loginLogin");
    const passInput = document.getElementById("loginPass");
    const login = loginInput ? loginInput.value.trim() : "";
    const password = passInput ? passInput.value : "";

    if (!login || !password) {
      if (authError) {
        authError.textContent = "Введите логин и пароль";
        authError.style.display = "block";
      }
      return;
    }

    if (!window.ClarityAuth || typeof ClarityAuth.loginUser !== "function") {
      console.error("auth.js: ClarityAuth.loginUser not found");
      if (authError) {
        authError.textContent = "Внутренняя ошибка авторизации";
        authError.style.display = "block";
      }
      return;
    }

    const submitBtn = formLogin.querySelector('button[type="submit"]');
    const prevText = submitBtn ? submitBtn.textContent : "";
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = "Входим...";
    }

    try {
      const user = await ClarityAuth.loginUser(login, password);

      if (user.role === "admin") {
        window.location.href = "../admin/index.html";
      } else {
        window.location.href = "../client/index.html";
      }
    } catch (e2) {
      console.error("login error", e2);
      if (authError) {
        authError.textContent =
          e2 && e2.message ? e2.message : "Ошибка авторизации";
        authError.style.display = "block";
      }
    } finally {
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = prevText || "Войти";
      }
    }
  });
}



function initRegisterForm() {
  const formReg = document.getElementById("formReg");
  const authError = document.getElementById("authError");
  if (!formReg) return;

  formReg.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (authError) {
      authError.textContent = "";
      authError.style.display = "none";
    }

    const regLogin = document.getElementById("regLogin");
    const regPass = document.getElementById("regPass");
    const regPass2 = document.getElementById("regPass2");

    const login = regLogin ? regLogin.value.trim() : "";
    const pass = regPass ? regPass.value : "";
    const pass2 = regPass2 ? regPass2.value : "";

    if (!login || !pass || !pass2) {
      if (authError) {
        authError.textContent = "Заполните все поля регистрации";
        authError.style.display = "block";
      }
      return;
    }

    if (pass !== pass2) {
      if (authError) {
        authError.textContent = "Пароли не совпадают";
        authError.style.display = "block";
      }
      return;
    }

    if (!window.ClarityAuth || typeof ClarityAuth.registerUser !== "function") {
      console.error("auth.js: ClarityAuth.registerUser not found");
      if (authError) {
        authError.textContent = "Внутренняя ошибка регистрации";
        authError.style.display = "block";
      }
      return;
    }

    const submitBtn = formReg.querySelector('button[type="submit"]');
    const prevText = submitBtn ? submitBtn.textContent : "";
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = "Регистрируем...";
    }

    try {
      await ClarityAuth.registerUser(login, pass);

  
      showAuthToast("Аккаунт создан. Теперь войдите под своим логином.", "success");

      
      const loginTab = document.querySelector(
        '.auth-tab[data-target="#block-login"]'
      );
      if (loginTab) {
        loginTab.click();
      }

      
      const loginInput = document.getElementById("loginLogin");
      if (loginInput) {
        loginInput.value = login;
      }
    } catch (e2) {
      console.error("register error", e2);
      if (authError) {
        authError.textContent =
          e2 && e2.message ? e2.message : "Ошибка регистрации";
        authError.style.display = "block";
      }
    } finally {
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = prevText || "Зарегистрироваться";
      }
    }
  });
}



function initForgotHandlers() {
  const btnForgot = document.getElementById("btnForgot");
  if (btnForgot) {
    btnForgot.addEventListener("click", () => {
      const modal = document.getElementById("forgotModal");
      if (modal) {
        const msgEl = document.getElementById("forgotMsg");
        if (msgEl) {
          msgEl.textContent = "";
          msgEl.style.display = "none";
        }
        modal.style.display = "flex"; 
      } else {
        restorePass(); 
      }
    });
  }

  const btnForgotClose = document.getElementById("btnForgotClose");
  if (btnForgotClose) {
    btnForgotClose.addEventListener("click", () => {
      const modal = document.getElementById("forgotModal");
      if (modal) {
        modal.style.display = "none"; 
      }
    });
  }

 
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      const modal = document.getElementById("forgotModal");
      if (modal && modal.style.display === "flex") {
        modal.style.display = "none";
      }
    }
  });
}



async function restorePass() {
  const loginInput = document.getElementById("forgotLogin");
  const passInput = document.getElementById("forgotPass");
  const pass2Input = document.getElementById("forgotPass2");
  const msgEl = document.getElementById("forgotMsg");

  if (msgEl) {
    msgEl.textContent = "";
    msgEl.style.display = "none";
  }

  const login = loginInput ? loginInput.value.trim() : "";
  const pass = passInput ? passInput.value : "";
  const pass2 = pass2Input ? pass2Input.value : "";

  if (!login || !pass || !pass2) {
    const text = "Заполните все поля";
    if (msgEl) {
      msgEl.textContent = text;
      msgEl.style.display = "block";
    } else {
      alert(text);
    }
    return;
  }

  if (pass !== pass2) {
    const text = "Пароли не совпадают";
    if (msgEl) {
      msgEl.textContent = text;
      msgEl.style.display = "block";
    } else {
      alert(text);
    }
    return;
  }

  if (!window.ClarityAuth || typeof ClarityAuth.resetPassword !== "function") {
    const text = "Внутренняя ошибка восстановления пароля";
    if (msgEl) {
      msgEl.textContent = text;
      msgEl.style.display = "block";
    } else {
      alert(text);
    }
    return;
  }

  try {
    await ClarityAuth.resetPassword(login, pass);
    const modal = document.getElementById("forgotModal");
    if (modal) {
      modal.style.display = "none";
    }
    showAuthToast("Пароль успешно обновлён. Теперь войдите с новым паролем.", "success");
  } catch (e) {
    console.error("restorePass error", e);
    const text =
      e && e.message ? e.message : "Ошибка при сохранении пароля";
    if (msgEl) {
      msgEl.textContent = text;
      msgEl.style.display = "block";
    } else {
      alert(text);
    }
  }
}

window.restorePass = restorePass;




function ensureToastRoot() {
  let root = document.querySelector(".toast-area");
  if (!root) {
    root = document.createElement("div");
    root.className = "toast-area";
    document.body.appendChild(root);
  }
  return root;
}

function showAuthToast(message, type = "success") {
  const root = ensureToastRoot();
  const toast = document.createElement("div");
  toast.className = "toast";
  if (type === "success") {
    toast.classList.add("toast--success");
  } else if (type === "error") {
    toast.classList.add("toast--error");
  }

  const icon = document.createElement("div");
  icon.className = "toast-icon";
  icon.textContent = type === "success" ? "✓" : "!";

  const body = document.createElement("div");
  body.className = "toast-body";
  body.textContent = message;

  toast.appendChild(icon);
  toast.appendChild(body);

  root.appendChild(toast);

 
  setTimeout(() => {
    toast.classList.add("toast--hide");
    toast.addEventListener("animationend", () => {
      toast.remove();
    });
  }, 3200);
}
