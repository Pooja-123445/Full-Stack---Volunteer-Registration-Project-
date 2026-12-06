const form = document.querySelector("#registration-form");
const statusMessage = document.querySelector("#form-status");
const registrations = document.querySelector("#registrations");
const count = document.querySelector("#registration-count");

function showStatus(message, isError = false) {
  statusMessage.textContent = message;
  statusMessage.classList.toggle("error", isError);
}

function renderRegistrations(items) {
  count.textContent = String(items.length);
  registrations.replaceChildren();
  if (!items.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "No registrations yet. New entries will appear here.";
    registrations.append(empty);
    return;
  }

  for (const volunteer of items) {
    const card = document.createElement("article");
    card.className = "registration";
    const name = document.createElement("strong");
    name.textContent = volunteer.name;
    const email = document.createElement("a");
    email.href = `mailto:${volunteer.email}`;
    email.textContent = volunteer.email;
    const interest = document.createElement("p");
    interest.textContent = volunteer.interest;
    const date = document.createElement("p");
    date.textContent = new Date(volunteer.created_at).toLocaleString();
    card.append(name, email, interest, date);
    registrations.append(card);
  }
}

async function loadRegistrations() {
  const response = await fetch("/api/volunteers");
  if (!response.ok) throw new Error("Could not load registrations.");
  const data = await response.json();
  renderRegistrations(data.volunteers);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = form.querySelector("button");
  button.disabled = true;
  showStatus("Saving your registration…");
  const formData = new FormData(form);
  try {
    const response = await fetch("/api/volunteers", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: formData.get("name"),
        email: formData.get("email"),
        interest: formData.get("interest"),
      }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Registration could not be saved.");
    form.reset();
    showStatus("Thanks — your interest has been registered on this device.");
    await loadRegistrations();
  } catch (error) {
    showStatus(error instanceof Error ? error.message : "Could not reach the local server.", true);
  } finally {
    button.disabled = false;
  }
});

loadRegistrations().catch((error) => showStatus(error.message, true));
