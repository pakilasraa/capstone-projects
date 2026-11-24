(function () {
  function openModal(id) {
    var dialog = document.getElementById(id);
    if (!dialog || typeof dialog.showModal !== "function") {
      return;
    }
    if (!dialog.open) {
      dialog.showModal();
    }
  }

  function closeModal(dialog) {
    if (dialog && dialog.open) {
      dialog.close();
    }
  }

  document.querySelectorAll(".office-modal[data-open='1']").forEach(function (dialog) {
    openModal(dialog.id);
  });

  document.querySelectorAll("[data-office-open]").forEach(function (trigger) {
    trigger.addEventListener("click", function () {
      var key = trigger.getAttribute("data-office-open");
      if (!key) {
        return;
      }
      openModal("modal-" + key);
    });
  });

  document.querySelectorAll("[data-office-close]").forEach(function (trigger) {
    trigger.addEventListener("click", function () {
      closeModal(trigger.closest("dialog"));
    });
  });

  document.querySelectorAll("dialog.office-modal").forEach(function (dialog) {
    dialog.addEventListener("click", function (event) {
      if (event.target === dialog) {
        closeModal(dialog);
      }
    });
  });
})();
