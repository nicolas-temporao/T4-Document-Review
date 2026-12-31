"use strict";

const byId = (id) => document.getElementById(id);
const labels = {
  box_14_employment_income: "Employment income",
  box_16_cpp_contributions: "CPP contributions",
  box_18_ei_premiums: "EI premiums",
  box_22_income_tax_deducted: "Income tax deducted",
  box_24_ei_insurable_earnings: "Insurable earnings",
  box_26_cpp_qpp_pensionable_earnings: "Pensionable earnings",
};
const currency = new Intl.NumberFormat("en-CA", {
  style: "currency",
  currency: "CAD",
});
const printed = (value) =>
  value ? currency.format(Number(value)) : "Unverified";
const valid = (value) =>
  typeof value === "string" && /^(?:[0-9]{1,10}\.[0-9]{2})?$/.test(value);
let records = [];
let current;
let pendingOnly = false;
let sample = null;
let exported = true;
let source = "";

function load(data, name, demo = false) {
  const next = [];
  for (const [key, label] of Object.entries(labels)) {
    const decision = data.decisions?.[key];
    if (!decision) continue;
    const { status, rule_value: ocr, visual_value: visual, reason } = decision;
    if (
      !valid(ocr) ||
      !valid(visual) ||
      typeof reason !== "string" ||
      !["review", "accepted"].includes(status) ||
      (status === "accepted" && (!ocr || ocr !== visual))
    )
      throw Error("Invalid decision");
    next.push({ key, label, ocr, visual, reason, status, confirmed: null });
  }
  if (next.length !== Object.keys(labels).length)
    throw Error("Incomplete amount set");
  records = next;
  document.querySelector("aside").hidden = false;
  sample = demo ? data.example : null;
  source = name;
  exported = true;
  pendingOnly = false;
  current = records.find(needsReview) || records[0];
  byId("source").textContent = demo ? "T4 slip · 2025" : name;
  byId("demo").hidden = !demo;
  render();
}
function needsReview(record) {
  return record.status === "review" && !record.confirmed;
}
function statusOf(record) {
  return record.confirmed
    ? "Confirmed"
    : needsReview(record)
      ? "Review"
      : "Matched";
}
function progress(pending) {
  const count = records.length - pending.length;
  byId("fraction").textContent = count + " of " + records.length + " resolved";
  byId("segments").replaceChildren(
    ...records.map((_, index) => {
      const segment = document.createElement("span");
      if (index < count) segment.className = "filled";
      return segment;
    }),
  );
  const totals = byId("totals");
  totals.replaceChildren();
  for (const status of ["Matched", "Review", "Confirmed"]) {
    const n = records.filter((record) => statusOf(record) === status).length;
    if (!n && status === "Confirmed") continue;
    const item = document.createElement("span");
    item.dataset.status = status;
    item.textContent =
      n + " " + (status === "Review" ? "to review" : status.toLowerCase());
    totals.append(item);
  }
}
function render() {
  const pending = records.filter(needsReview);
  progress(pending);
  byId("all").setAttribute("aria-pressed", String(!pendingOnly));
  byId("pending").setAttribute("aria-pressed", String(pendingOnly));
  byId("pending").textContent = "Needs review (" + pending.length + ")";
  byId("pending").disabled = !pending.length;
  byId("message").textContent = pending.length
    ? pending.length === 1
      ? "One amount needs a second look."
      : pending.length + " amounts need a second look."
    : "All listed amounts reviewed. Export your decisions to save them.";
  byId("download").disabled = false;
  byId("rows").replaceChildren();
  for (const record of pendingOnly ? pending : records) {
    const row = document.createElement("button");
    row.className = "row";
    row.setAttribute("aria-pressed", String(record === current));
    const status = statusOf(record);
    const amount = record.confirmed || (needsReview(record) ? "" : record.ocr);
    const parts = [
      record.key.split("_")[1],
      record.label,
      amount ? printed(amount) : "Held",
      status,
    ];
    for (const part of parts) {
      const span = document.createElement("span");
      span.textContent = part;
      row.append(span);
    }
    row.dataset.status = status;
    row.lastElementChild.className = "badge";
    row.lastElementChild.dataset.status = status;
    row.onclick = () => {
      current = record;
      render();
      byId("rows")
        .querySelector("[aria-pressed=true]")
        .focus({ preventScroll: true });
      if (matchMedia("(max-width: 940px)").matches)
        document.querySelector("aside").scrollIntoView({ block: "start" });
    };
    byId("rows").append(row);
  }
  const state = statusOf(current);
  const box = "Box " + current.key.split("_")[1];
  byId("label").textContent = current.label;
  byId("box").textContent = box;
  byId("state").textContent = state === "Review" ? "Needs review" : state;
  byId("state").dataset.status = state;
  byId("ocr").textContent = printed(current.ocr);
  byId("visual").textContent = printed(current.visual);
  document.querySelector("aside").dataset.status = state;
  byId("reason").textContent = current.confirmed
    ? "You confirmed this amount. Export to save your decision."
    : sample && needsReview(current)
      ? current.visual
        ? "The two readings differ. Check the amount on the slip."
        : "The visual check couldn’t verify the box label. Check the original slip."
      : current.reason;
  byId("slip").hidden = !sample;
  byId("slip-title").textContent = box + " · " + current.label;
  byId("original").textContent = sample ? printed(sample[current.key]) : "";
  byId("decision").hidden = Boolean(current.confirmed);
  byId("confirmation").hidden = !current.confirmed;
  byId("amount-saved").textContent = "Confirmed: " + printed(current.confirmed);
  byId("next").hidden = !pending.some((item) => item !== current);
  byId("amount").value = "";
}
byId("next").onclick = () => {
  const index = records.indexOf(current);
  const ordered = records.slice(index + 1).concat(records.slice(0, index));
  current = ordered.find(needsReview) ?? current;
  render();
};
byId("decision").onsubmit = (event) => {
  event.preventDefault();
  const value = byId("amount").value;
  if (!value || !valid(value)) return;
  current.confirmed = value;
  exported = false;
  const next = records.find(needsReview);
  if (next) current = next;
  else pendingOnly = false;
  render();
  if (next) byId("amount").focus();
};
byId("undo").onclick = () => {
  current.confirmed = null;
  exported = false;
  render();
};
byId("all").onclick = () => {
  pendingOnly = false;
  render();
};
byId("pending").onclick = () => {
  pendingOnly = true;
  if (!needsReview(current)) current = records.find(needsReview);
  render();
};
byId("download").onclick = () => {
  const amounts = records.map((r) => ({
    ...r,
    decision: r.confirmed ? "manually_confirmed" : r.status,
    value: r.confirmed || (needsReview(r) ? null : r.ocr),
  }));
  const data = JSON.stringify({ source, amounts }, null, 2);
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([data], { type: "application/json" }),
  );
  link.download = "reviewed-amounts.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  exported = true;
};
byId("open").onclick = () => {
  if (
    !exported &&
    !confirm("Replace the current review? Unexported changes will be lost.")
  )
    return;
  byId("file").click();
};
byId("file").onchange = async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  event.target.value = "";
  try {
    if (file.size > 10_000_000) throw Error("File too large");
    load(JSON.parse(await file.text()), file.name);
  } catch {
    byId("message").textContent =
      "Could not open file. Choose a pipeline JSON under 10 MB. The previous review is unchanged.";
  }
};
window.addEventListener("beforeunload", (event) => {
  if (!exported) {
    event.preventDefault();
    event.returnValue = true;
  }
});
byId("open").disabled = true;
document.querySelector("aside").hidden = true;
fetch("/example.json")
  .then((response) => response.json())
  .then((data) => load(data, "fictional-example", true))
  .catch(
    () =>
      (byId("message").textContent =
        "Example unavailable. Start python -m src.review."),
  )
  .finally(() => {
    byId("open").disabled = false;
    document.querySelector("aside").hidden = !records.length;
  });
