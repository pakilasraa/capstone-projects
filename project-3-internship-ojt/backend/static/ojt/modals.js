(function () {
  function formOf(modal) {
    return modal.querySelector("form");
  }

  function isDirty(form) {
    if (!form) return false;
    return Array.prototype.some.call(form.elements, function (el) {
      if (!el.name || el.type === "hidden" || el.disabled) return false;
      if (el.type === "checkbox" || el.type === "radio") return el.checked !== el.defaultChecked;
      return el.value !== el.defaultValue;
    });
  }

  function openModal(modal) {
    modal.hidden = false;
    document.body.classList.add("ojt-modal-open");
    var field = modal.querySelector("input:not([type=hidden]), select, textarea");
    if (field) field.focus();
  }

  function closeModal(modal, force) {
    var form = formOf(modal);
    if (!force && isDirty(form) && !window.confirm("Discard unsaved changes?")) return;
    modal.hidden = true;
    document.body.classList.remove("ojt-modal-open");
  }

  document.addEventListener("click", function (event) {
    var opener = event.target.closest("[data-open-modal]");
    if (opener) {
      var modal = document.getElementById(opener.getAttribute("data-open-modal"));
      if (!modal) return;
      if (opener.dataset.orgId) {
        var orgField = modal.querySelector("[name=organization_id]");
        var orgLabel = modal.querySelector("[data-org-label]");
        if (orgField) orgField.value = opener.dataset.orgId;
        if (orgLabel) orgLabel.textContent = opener.dataset.orgName || "";
        var siteForm = formOf(modal);
        if (siteForm) siteForm.reset();
        if (orgField) orgField.value = opener.dataset.orgId;
      }
      if (opener.dataset.reviewAction) {
        fillReview(modal, opener);
      }
      if (opener.hasAttribute("data-bind-form")) {
        bindForm(modal, opener);
      }
      openModal(modal);
      return;
    }

    var closer = event.target.closest("[data-close-modal]");
    if (closer) {
      closeModal(closer.closest(".ojt-modal"), false);
    }
  });

  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    var modal = document.querySelector(".ojt-modal:not([hidden])");
    if (modal) closeModal(modal, false);
  });

  function syncDefaults(form) {
    Array.prototype.forEach.call(form.elements, function (el) {
      if (!el || el.type === "hidden") return;
      if (el.type === "checkbox" || el.type === "radio") {
        el.defaultChecked = el.checked;
        return;
      }
      if (el.tagName === "SELECT") {
        Array.prototype.forEach.call(el.options, function (opt) {
          opt.defaultSelected = opt.selected;
        });
        return;
      }
      el.defaultValue = el.value;
    });
  }

  function bindForm(modal, opener) {
    var form = formOf(modal);
    if (!form) return;
    Array.prototype.forEach.call(opener.attributes, function (attr) {
      if (attr.name.indexOf("data-set-") !== 0) return;
      var field = form.elements[attr.name.slice("data-set-".length)];
      if (field) field.value = attr.value;
    });
    syncDefaults(form);
  }

  function setText(modal, key, value) {
    var node = modal.querySelector("[data-field='" + key + "']");
    if (node) node.textContent = value || "—";
  }

  function fillReview(modal, button) {
    var form = formOf(modal);
    if (form) form.action = button.dataset.reviewAction;
    ["intern", "org", "date", "timeIn", "timeOut", "hours", "coords", "notes", "title"].forEach(function (key) {
      var raw = button.getAttribute("data-" + key.replace(/[A-Z]/g, function (m) { return "-" + m.toLowerCase(); }));
      setText(modal, key, raw);
    });
    var map = modal.querySelector("[data-map-link]");
    if (map) {
      if (button.dataset.map) {
        map.hidden = false;
        map.href = button.dataset.map;
      } else {
        map.hidden = true;
      }
    }
    var file = modal.querySelector("[data-file-link]");
    if (file) {
      if (button.dataset.file) {
        file.hidden = false;
        file.href = button.dataset.file;
      } else {
        file.hidden = true;
      }
    }
    var narrative = modal.querySelector("[data-field='narrative']");
    if (narrative) narrative.textContent = button.dataset.narrative || "—";
    var notes = form && form.querySelector("[name=review_notes]");
    if (notes) notes.value = "";
  }
})();
