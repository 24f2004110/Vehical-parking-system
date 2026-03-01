document.addEventListener("DOMContentLoaded", () => {

    // ---------- LOGIN ----------
    const loginForm = document.getElementById("loginForm");
    if (loginForm) {
        loginForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const username = document.getElementById("username").value.trim();
            const password = document.getElementById("password").value.trim();

            const res = await fetch("/api/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ username, password }),
            });

            const data = await res.json();
            const msgBox = document.getElementById("loginMsg");
            msgBox.innerText = data.message;
            msgBox.style.color = res.ok ? "green" : "red";
        });
    }

    // ---------- REGISTER ----------
    const registerForm = document.getElementById("registerForm");
    if (registerForm) {
        registerForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const username = document.getElementById("username").value.trim();
            const password = document.getElementById("password").value.trim();
            const role = document.getElementById("role").value;

            const res = await fetch("/api/register", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ username, password, role }),
            });

            const data = await res.json();
            const msgBox = document.getElementById("registerMsg");
            msgBox.innerText = data.message;
            msgBox.style.color = res.ok ? "green" : "red";
        });
    }
});
