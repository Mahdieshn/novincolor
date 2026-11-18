// Drag-and-drop ordering for admin changelists (see SortableAdminMixin in catalog/admin.py).
(function () {
  "use strict";
  var table = document.getElementById("result_list");
  if (!table || !table.tBodies[0]) return;
  var body = table.tBodies[0];
  var dragged = null;

  function csrf() {
    var m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    if (m) return decodeURIComponent(m[1]);
    var input = document.querySelector("[name=csrfmiddlewaretoken]");
    return input ? input.value : "";
  }

  function rows() { return Array.prototype.slice.call(body.rows); }

  function rowId(row) { return row.querySelector(".sort-handle").getAttribute("data-id"); }

  function save() {
    var form = new URLSearchParams();
    rows().forEach(function (row) { form.append("ids", rowId(row)); });
    return fetch(window.location.pathname + "reorder/", {
      method: "POST",
      headers: { "X-CSRFToken": csrf() },
      credentials: "same-origin",
      body: form,
    }).then(function (res) {
      if (!res.ok) throw new Error(res.status);
      return res.json();
    }).then(function (orders) {
      // Keep the quick-edit inputs in step so a later "Save" does not undo the drag.
      rows().forEach(function (row) {
        var input = row.querySelector("input[name$='-sort_order']");
        var value = orders[rowId(row)];
        if (input && value !== undefined) input.value = value;
      });
    });
  }

  rows().forEach(function (row) {
    var handle = row.querySelector(".sort-handle");
    if (!handle) return;
    handle.addEventListener("mousedown", function () { row.draggable = true; });
    row.addEventListener("dragstart", function (e) {
      dragged = row;
      e.dataTransfer.effectAllowed = "move";
      e.dataTransfer.setData("text/plain", rowId(row));
      row.classList.add("sort-dragging");
    });
    row.addEventListener("dragover", function (e) {
      if (!dragged || dragged === row) return;
      e.preventDefault();
      var after = e.clientY > row.getBoundingClientRect().top + row.offsetHeight / 2;
      body.insertBefore(dragged, after ? row.nextSibling : row);
    });
    row.addEventListener("drop", function (e) { e.preventDefault(); });
    row.addEventListener("dragend", function () {
      row.draggable = false;
      row.classList.remove("sort-dragging");
      if (!dragged) return;
      dragged = null;
      body.classList.add("sort-saving");
      save().catch(function () {
        alert("ذخیرهٔ ترتیب انجام نشد. صفحه را دوباره بارگذاری کنید.");
      }).then(function () { body.classList.remove("sort-saving"); });
    });
  });
})();
