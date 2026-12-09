import { categories, filterArticles } from "./articles.js";

const filterBar = document.querySelector("#filters");
const grid = document.querySelector("#articles");
const counts = document.querySelector("#counts");
const form = document.querySelector("#signup");
const feedback = document.querySelector("#feedback");

function newText(tag, content, className) {
  const el = document.createElement(tag);
  el.textContent = content;
  if (className) el.className = className;
  return el;
}

function render(category) {
  const posts = filterArticles(category);
  counts.textContent = `${posts.length} ${posts.length === 1 ? "article" : "articles"}`;
  for (const button of filterBar.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", String(button.textContent === category));
  }
  grid.replaceChildren(...posts.map(post => {
    const card = document.createElement("article");
    card.className = "article";
    card.dataset.cat = post.category;
    const details = document.createElement("details");
    details.append(newText("summary", `Read article: ${post.title}`), ...post.body.map(line => newText("p", line)));
    card.append(
      newText("p", `${post.category} · ${post.minutes} min read`, "article-meta"),
      newText("h3", post.title),
      newText("p", post.summary),
      details
    );
    return card;
  }));
}

for (const category of categories) {
  const button = newText("button", category);
  button.type = "button";
  button.addEventListener("click", () => render(category));
  filterBar.append(button);
}
render("All");

form.addEventListener("submit", async event => {
  event.preventDefault();
  const button = form.querySelector("button");
  button.disabled = true;
  feedback.textContent = "Saving signup…";
  try {
    const response = await fetch("/api/subscribe", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({email: form.elements.email.value})
    });
    const data = await response.json();
    feedback.textContent = response.ok ? data.message : (data.error ?? "Could not save your signup.");
    if (response.ok) form.reset();
  } catch {
    feedback.textContent = "Could not reach the signup service. Please try again.";
  } finally {
    button.disabled = false;
  }
});
