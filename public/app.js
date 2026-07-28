const form = document.querySelector("#issue-form");
const imageInput = document.querySelector("#images");
const previews = document.querySelector("#previews");
const result = document.querySelector("#result");
const resultLabel = document.querySelector("#result-label");
const submit = document.querySelector("#submit");
let images = [];

function escapeHtml(value) { return value.replace(/[&<>'"]/g, (char) => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", "'":"&#39;", '"':"&quot;" })[char]); }
function markdown(text) {
  return escapeHtml(text).replace(/^### (.*)$/gm, "<h3>$1</h3>").replace(/^## (.*)$/gm, "<h2>$1</h2>").replace(/^\d+\. (.*)$/gm, "<li>$1</li>").replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>").replace(/\n/g, "<br>").replace(/(<li>.*?<\/li>)(<br>)+/g, "$1");
}
function renderPreviews() {
  previews.innerHTML = images.map((image, index) => `<div class="preview"><img src="${image.dataUrl}" alt="Attached screenshot ${index + 1}"><button type="button" data-index="${index}" aria-label="Remove image ${index + 1}">×</button></div>`).join("");
}
imageInput.addEventListener("change", async () => {
  const selected = [...imageInput.files].slice(0, 4);
  const total = selected.reduce((sum, file) => sum + file.size, 0);
  if (total > 8 * 1024 * 1024) { alert("Keep all images below 8 MB in total."); imageInput.value = ""; return; }
  images = await Promise.all(selected.map((file) => new Promise((resolve) => { const reader = new FileReader(); reader.onload = () => resolve({ name: file.name, dataUrl: reader.result }); reader.readAsDataURL(file); })));
  renderPreviews();
});
previews.addEventListener("click", (event) => { if (event.target.matches("button")) { images.splice(Number(event.target.dataset.index), 1); renderPreviews(); } });
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const issue = form.issue.value.trim();
  if (!issue) { form.issue.focus(); return; }
  submit.disabled = true; resultLabel.textContent = "Investigating"; result.className = "result loading"; result.innerHTML = "<div class='spinner'></div><p>Reading the evidence and tracing likely causes…</p>";
  try {
    const response = await fetch("/api/analyze", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ issue, context: form.context.value.trim(), images }) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Could not analyze this issue.");
    resultLabel.textContent = "Resolution plan ready"; result.className = "result"; result.innerHTML = markdown(data.result);
  } catch (error) { resultLabel.textContent = "Analysis paused"; result.className = "result error"; result.innerHTML = `<h2>We couldn’t complete the analysis</h2><p>${escapeHtml(error.message)}</p>`; }
  finally { submit.disabled = false; }
});
