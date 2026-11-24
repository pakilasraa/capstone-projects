(function () {
  function syncStudentFields(form) {
    if (!form) {
      return;
    }
    var role = form.querySelector('[name="role"]');
    var studentBlock = form.querySelector("[data-people-student-fields]");
    if (!role || !studentBlock) {
      return;
    }
    var isStudent = role.value === "student";
    studentBlock.hidden = !isStudent;
    studentBlock.querySelectorAll("input").forEach(function (input) {
      if (isStudent) {
        input.removeAttribute("disabled");
      } else {
        input.setAttribute("disabled", "disabled");
      }
    });
  }

  document.querySelectorAll("form").forEach(function (form) {
    var role = form.querySelector('[name="role"]');
    if (!role || !form.querySelector("[data-people-student-fields]")) {
      return;
    }
    syncStudentFields(form);
    role.addEventListener("change", function () {
      syncStudentFields(form);
    });
  });
})();
