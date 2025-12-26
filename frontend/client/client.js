import { initAnalysisPage } from "./analysis-page.js";

document.addEventListener("DOMContentLoaded", () => {
  initClientPage();
});

async function initClientPage() {
  
  if (!window.ClarityAuth) {
    console.error("ClarityAuth not found");
    window.location.href = "../auth/index.html";
    return;
  }

  try {
    
    const user = await window.ClarityAuth.requireAuth("client");
   
    if (!user) {
      return;
    }

  
    const authData =
      typeof window.ClarityAuth.getAuth === "function"
        ? window.ClarityAuth.getAuth()
        : null;

    if (!authData || !authData.token) {
      console.warn("No auth data or token in storage");
      window.location.href = "../auth/index.html";
      return;
    }

   
    initAnalysisPage({
      token: authData.token,
      user: user,
    });
  } catch (e) {
    console.error("initClientPage error", e);
    window.location.href = "../auth/index.html";
  }
}

const file = document.getElementById("file");
const btnPick = document.getElementById("btnPickFile");
const fileText = document.getElementById("fileFieldText");

btnPick.addEventListener("click", () => file.click());

file.addEventListener("change", () => {
  const count = (file.files && file.files.length) ? file.files.length : 0;
  fileText.textContent = count ? `Выбрано файлов: ${count}` : "Файлы не выбраны";
});




