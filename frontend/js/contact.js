function getFieldError(field) {
  const value = field.value.trim();
  const label = field.labels?.[0]?.textContent ?? "This field";

  if (value === "") {
    return `Please enter ${label.toLowerCase()}.`;
  }

  if (field.name === "name" && value.length < field.minLength) {
    return `Please enter a name with at least ${field.minLength} characters.`;
  }

  if (field.name === "subject" && value.length < field.minLength) {
    return `Please enter a subject with at least ${field.minLength} characters.`;
  }

  if (field.name === "message" && value.length < field.minLength) {
    return `Please enter a message with at least ${field.minLength} characters.`;
  }

  if (field.type === "email" && field.validity.typeMismatch) {
    return "Please enter a valid email address.";
  }

  return "";
}

function validateField(field) {
  const error = document.querySelector(`#${field.id}-error`);
  if (!error) {
    return false;
  }

  const message = getFieldError(field);
  error.textContent = message;
  error.hidden = message === "";

  if (message) {
    field.setAttribute("aria-invalid", "true");
  } else {
    field.removeAttribute("aria-invalid");
  }

  return message === "";
}

export function initializeContactForm() {
  const form = document.querySelector("#contact-form");
  if (!form) {
    return;
  }

  const fields = [...form.querySelectorAll("input, textarea")];
  const status = document.querySelector("#contact-form-status");
  let submittedForValidation = false;

  fields.forEach((field) => {
    field.addEventListener("input", () => {
      status.textContent = "";
      if (submittedForValidation) {
        validateField(field);
      }
    });
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    submittedForValidation = true;

    const invalidFields = fields.filter((field) => !validateField(field));
    if (invalidFields.length > 0) {
      status.textContent = "Please review the highlighted fields.";
      invalidFields[0].focus();
      return;
    }

    status.textContent =
      "Your details look complete, but this form is not connected. Nothing was sent or saved.";
  });
}
