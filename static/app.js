const form = document.getElementById("generator-form");
const qrImage = document.getElementById("qr-image");
const qrState = document.getElementById("qr-state");
const payloadOutput = document.getElementById("payload-output");
const localErrors = document.getElementById("local-errors");
const nbsStatus = document.getElementById("nbs-status");
const nbsOutput = document.getElementById("nbs-output");
const downloadLink = document.getElementById("download-link");

function renderLocalErrors(errors) {
  if (!errors.length) {
    localErrors.classList.remove("muted");
    localErrors.innerHTML = "<li>Lokalna validacija je prošla.</li>";
    return;
  }

  localErrors.classList.remove("muted");
  localErrors.innerHTML = errors.map((error) => `<li>${error}</li>`).join("");
}

function renderNbsStatus(validation) {
  if (!validation) {
    nbsStatus.textContent = "Nije pokrenuta";
    nbsStatus.className = "status-badge neutral";
    nbsOutput.textContent = "-";
    return;
  }

  const statusCode = validation.s?.code;
  const success = statusCode === 0;
  nbsStatus.textContent = success ? "NBS: OK" : `NBS: greška ${statusCode}`;
  nbsStatus.className = `status-badge ${success ? "success" : "error"}`;
  nbsOutput.textContent = JSON.stringify(validation, null, 2);
}

async function submitForm(event) {
  event.preventDefault();

  const data = Object.fromEntries(new FormData(form).entries());

  qrState.classList.remove("hidden");
  qrState.textContent = "Generisanje u toku...";
  qrImage.classList.add("hidden");
  downloadLink.classList.add("hidden");
  payloadOutput.textContent = "Priprema payload-a...";
  localErrors.innerHTML = "<li>Provera polja u toku...</li>";
  nbsStatus.textContent = "NBS validacija u toku";
  nbsStatus.className = "status-badge neutral";
  nbsOutput.textContent = "...";

  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    });

    const result = await response.json();
    payloadOutput.textContent = result.payload || "Payload nije formiran.";

    if (!response.ok) {
      renderLocalErrors(result.errors || ["Došlo je do greške pri lokalnoj validaciji."]);
      renderNbsStatus(null);
      qrState.classList.remove("hidden");
      qrState.textContent = "Ispravi greške i pokušaj ponovo.";
      return;
    }

    renderLocalErrors([]);
    renderNbsStatus(result.nbsValidation);

    qrImage.src = result.qrDataUrl;
    qrImage.classList.remove("hidden");
    qrState.classList.add("hidden");

    downloadLink.href = result.qrDataUrl;
    downloadLink.classList.remove("hidden");
  } catch (error) {
    renderLocalErrors(["Aplikacija nije uspela da kontaktira backend."]);
    renderNbsStatus(null);
    qrState.classList.remove("hidden");
    qrState.textContent = "Backend trenutno nije dostupan.";
    payloadOutput.textContent = "Greška prilikom obrade zahteva.";
  }
}

form.addEventListener("submit", submitForm);

