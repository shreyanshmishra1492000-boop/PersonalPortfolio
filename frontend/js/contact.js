import { ApiError, submitContact } from "./api.js";

function getFieldError(field) {
  const value = field.value.trim();
  const label = field.labels?.[0]?.textContent ?? "This field";

  if (value === "") {
    return `Please enter ${label.toLowerCase()}.`;
  }
  if (value.length < field.minLength) {
    return `Please enter at least ${field.minLength} characters.`;
  }
  if (value.length > field.maxLength) {
    return `Please enter no more than ${field.maxLength} characters.`;
  }
  if (field.type === "email" && field.validity.typeMismatch) {
    return "Please enter a valid email address.";
  }

  return "";
}

function updateFieldError(field, message) {
  const error = document.querySelector(`#${field.id}-error`);
  if (!error) {
    return;
  }

  error.textContent = message;
  error.hidden = message === "";
  if (message) {
    field.setAttribute("aria-invalid", "true");
  } else {
    field.removeAttribute("aria-invalid");
  }
}

function setFormStatus(status, message, isError = false) {
  status.textContent = message;
  status.setAttribute("role", isError ? "alert" : "status");
  status.setAttribute("aria-live", isError ? "assertive" : "polite");
}

function applyServerValidationErrors(form, error) {
  if (!(error instanceof ApiError) || error.status !== 422) {
    return [];
  }

  const invalidFields = [];
  const details = error.body?.errors;
  if (!Array.isArray(details)) {
    return invalidFields;
  }

  details.forEach((detail) => {
    const fieldName = typeof detail.location === "string"
      ? detail.location.split(".").pop()
      : "";
    const field = form.elements.namedItem(fieldName);
    if (!(field instanceof HTMLInputElement || field instanceof HTMLTextAreaElement)) {
      return;
    }

    updateFieldError(field, detail.message || "Please check this field.");
    invalidFields.push(field);
  });

  return invalidFields;
}

export function initializeContactForm() {
  const form = document.querySelector("#contact-form");
  if (!form) {
    return;
  }

  const fields = [...form.querySelectorAll("input, textarea")];
  const status = document.querySelector("#contact-form-status");
  const submitButton = form.querySelector('button[type="submit"]');
  let submittedForValidation = false;
  let submitting = false;
  let submissionComplete = false;

  fields.forEach((field) => {
    field.addEventListener("input", () => {
      setFormStatus(status, "");
      if (submissionComplete) {
        submissionComplete = false;
        submitButton.disabled = false;
      }
      if (submittedForValidation) {
        updateFieldError(field, getFieldError(field));
      }
    });
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (submitting || submissionComplete) {
      return;
    }
    submittedForValidation = true;

    const invalidFields = fields.filter((field) => {
      const message = getFieldError(field);
      updateFieldError(field, message);
      return message !== "";
    });
    if (invalidFields.length > 0) {
      setFormStatus(status, "Please review the highlighted fields.", true);
      invalidFields[0].focus();
      return;
    }

    const payload = Object.fromEntries(
      fields.map((field) => [field.name, field.value.trim()]),
    );
    submitting = true;
    submitButton.disabled = true;
    form.setAttribute("aria-busy", "true");
    setFormStatus(status, "Sending your message…");

    try {
      const response = await submitContact(payload);
      submissionComplete = true;
      setFormStatus(status, response.detail || "Your message has been received.");
    } catch (error) {
      const serverInvalidFields = applyServerValidationErrors(form, error);
      if (serverInvalidFields.length > 0) {
        setFormStatus(status, "The server rejected some fields. Please review them.", true);
        serverInvalidFields[0].focus();
      } else if (error instanceof ApiError && error.status === 422) {
        setFormStatus(status, "The server rejected this message. Check the details and try again.", true);
      } else {
        setFormStatus(
          status,
          "We could not confirm receipt of your message. Check your connection and try again later.",
          true,
        );
      }
    } finally {
      submitting = false;
      form.removeAttribute("aria-busy");
      submitButton.disabled = submissionComplete;
    }
  });
}
