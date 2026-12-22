import { apiRequest } from "./api.js";

const WELCOME_MESSAGE =
  "Hi! Ask me about Shreyansh’s skills, education, projects, or technical decisions.";
const MAX_HISTORY_MESSAGES = 8;
const MAX_HISTORY_CHARACTERS = 12_000;

export function initializeAssistant() {
  const launcher = document.querySelector("#assistant-launcher");
  const panel = document.querySelector("#assistant-panel");
  const closeButton = document.querySelector("#assistant-close");
  const clearButton = document.querySelector("#assistant-clear");
  const form = document.querySelector("#assistant-form");
  const input = document.querySelector("#assistant-input");
  const sendButton = document.querySelector("#assistant-send");
  const log = document.querySelector("#assistant-log");
  const status = document.querySelector("#assistant-status");
  const suggestions = document.querySelector("#assistant-suggestions");

  if (!launcher || !panel || !form || !input || !log || !status) {
    return;
  }

  let conversation = [];
  let activeRequest = null;

  function setStatus(message, isError = false) {
    status.textContent = message;
    status.setAttribute("role", isError ? "alert" : "status");
    status.setAttribute("aria-live", isError ? "assertive" : "polite");
  }

  function scrollToLatest() {
    log.scrollTop = log.scrollHeight;
  }

  function appendMessage(role, content, { loading = false } = {}) {
    const article = document.createElement("article");
    article.className = `assistant-message assistant-message--${role}`;
    if (loading) {
      article.classList.add("assistant-message--loading");
      article.setAttribute("role", "status");
    }

    const paragraph = document.createElement("p");
    paragraph.className = "assistant-message__content";
    if (loading) {
      paragraph.append(document.createTextNode(content));
      const dots = document.createElement("span");
      dots.className = "assistant-loading-dots";
      dots.setAttribute("aria-hidden", "true");
      for (let index = 0; index < 3; index += 1) {
        dots.append(document.createElement("span"));
      }
      paragraph.append(dots);
    } else {
      paragraph.textContent = content;
    }
    article.append(paragraph);
    log.append(article);
    scrollToLatest();
    return article;
  }

  function buildRequestHistory() {
    let start = Math.max(0, conversation.length - MAX_HISTORY_MESSAGES);
    if (conversation[start]?.role === "assistant") {
      start += 1;
    }
    const history = conversation.slice(start);
    const characterCount = () =>
      history.reduce((total, turn) => total + turn.content.length, 0);

    while (history.length > 1 && characterCount() > MAX_HISTORY_CHARACTERS) {
      history.splice(0, history[0].role === "user" && history[1]?.role === "assistant" ? 2 : 1);
    }
    return history;
  }

  function setBusy(isBusy) {
    input.disabled = isBusy;
    sendButton.disabled = isBusy;
    form.setAttribute("aria-busy", String(isBusy));
  }

  function setPanelOpen(isOpen) {
    panel.hidden = !isOpen;
    launcher.setAttribute("aria-expanded", String(isOpen));
    launcher.setAttribute(
      "aria-label",
      isOpen ? "Close portfolio assistant" : "Open portfolio assistant",
    );
    if (isOpen) {
      window.requestAnimationFrame(() => input.focus());
    } else {
      launcher.focus();
    }
  }

  function clearConversation() {
    activeRequest?.abort();
    activeRequest = null;
    conversation = [];
    log.replaceChildren(appendWelcome());
    suggestions.hidden = false;
    input.value = "";
    setStatus("");
    setBusy(false);
    input.focus();
  }

  function appendWelcome() {
    const article = document.createElement("article");
    article.className = "assistant-message assistant-message--assistant";
    const paragraph = document.createElement("p");
    paragraph.className = "assistant-message__content";
    paragraph.textContent = WELCOME_MESSAGE;
    article.append(paragraph);
    return article;
  }

  function getErrorMessage(error) {
    if (error.status === 422) {
      return "That question or conversation is too long. Shorten it or clear the conversation and try again.";
    }
    if (error.status === 429) {
      return error.message;
    }
    if (error.status === 503 || error.status >= 500 || error.status === null) {
      return "The assistant is temporarily unavailable. Please try again later.";
    }
    return error.message || "The assistant could not answer. Please try again.";
  }

  async function submitQuestion(event) {
    event.preventDefault();
    if (activeRequest || !form.reportValidity()) {
      return;
    }
    const message = input.value.trim();
    if (!message) {
      input.focus();
      return;
    }

    conversation.push({ role: "user", content: message });
    appendMessage("user", message);
    suggestions.hidden = true;
    const loadingMessage = appendMessage("loading", "Thinking");
    const controller = new AbortController();
    activeRequest = controller;
    setBusy(true);
    setStatus("Preparing a grounded answer…");

    try {
      const response = await apiRequest("/assistant/chat", {
        method: "POST",
        body: JSON.stringify({ messages: buildRequestHistory() }),
        signal: controller.signal,
      });
      if (activeRequest !== controller) {
        return;
      }
      loadingMessage.remove();
      conversation.push({ role: "assistant", content: response.reply });
      appendMessage("assistant", response.reply);
      input.value = "";
      setStatus("");
    } catch (error) {
      if (error.name === "AbortError" || activeRequest !== controller) {
        return;
      }
      loadingMessage.remove();
      conversation.pop();
      setStatus(getErrorMessage(error), true);
    } finally {
      if (activeRequest === controller) {
        activeRequest = null;
        setBusy(false);
      }
    }
  }

  launcher.addEventListener("click", () => setPanelOpen(panel.hidden));
  closeButton.addEventListener("click", () => setPanelOpen(false));
  clearButton.addEventListener("click", clearConversation);
  form.addEventListener("submit", submitQuestion);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });
  suggestions.querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      input.value = button.textContent.trim();
      input.focus();
      form.requestSubmit();
    });
  });
  panel.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      setPanelOpen(false);
    }
  });
}
