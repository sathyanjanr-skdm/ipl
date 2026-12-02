(() => {
  const FIELDS = ["bat_team", "bowl_team", "venue", "batsman", "bowler"];
  const $ = (id) => document.getElementById(id);
  const form = $("form");
  const submit = $("submit");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let options = null;

  const norm = (s) => s.toLowerCase().trim();

  function fillSelect(el, items, placeholder) {
    el.innerHTML = "";
    const first = new Option(placeholder, "");
    el.appendChild(first);
    items.forEach((v) => el.appendChild(new Option(v, v)));
  }

  function fillList(el, items) {
    el.innerHTML = "";
    items.forEach((v) => el.appendChild(new Option(v)));
  }

  async function loadOptions() {
    try {
      const res = await fetch("/api/options");
      if (!res.ok) throw new Error();
      options = await res.json();
      fillSelect($("bat_team"), options.bat_team, "Select batting team");
      fillSelect($("bowl_team"), options.bowl_team, "Select bowling team");
      fillSelect($("venue"), options.venue, "Select venue");
      fillList($("batsmen"), options.batsman);
      fillList($("bowlers"), options.bowler);
      submit.disabled = false;
      submit.textContent = "Predict score";
    } catch {
      submit.textContent = "Retry loading options";
      submit.disabled = false;
      submit.dataset.retry = "1";
      showFormError("Couldn’t load teams and players. Check your connection and try again.");
    }
  }

  function clearErrors() {
    document.querySelectorAll(".error").forEach((e) => (e.textContent = ""));
    document.querySelectorAll(".field.invalid").forEach((f) => f.classList.remove("invalid"));
  }

  function showFieldError(name, msg) {
    $("err-" + name).textContent = msg;
    $(name).closest(".field").classList.add("invalid");
  }

  function showFormError(msg) { $("err-form").textContent = msg; }

  function validate(values) {
    const errors = {};
    FIELDS.forEach((f) => {
      const list = options[f];
      if (!values[f]) errors[f] = f === "batsman" || f === "bowler" ? "Enter a name." : "Make a selection.";
      else if (!list.some((x) => norm(x) === norm(values[f]))) errors[f] = "Choose a name from the list.";
    });
    if (!errors.bat_team && !errors.bowl_team && norm(values.bat_team) === norm(values.bowl_team)) {
      errors.bowl_team = "Batting and bowling teams must be different.";
    }
    return errors;
  }

  // ----- scoreboard tiles -----
  function renderTiles(chars) {
    $("tiles").innerHTML = chars.map((c) => `<span class="tile">${c}</span>`).join("");
  }

  function revealScore(score) {
    const digits = String(score).split("");
    if (reduceMotion) return renderTiles(digits);

    renderTiles(digits.map(() => "0"));
    const tiles = [...document.querySelectorAll("#tiles .tile")];
    const start = performance.now();
    const settleAt = digits.map((_, i) => 500 + i * 260);
    const timer = setInterval(() => {
      const t = performance.now() - start;
      tiles.forEach((tile, i) => {
        tile.textContent = t >= settleAt[i] ? digits[i] : Math.floor(Math.random() * 10);
      });
      if (t >= settleAt[settleAt.length - 1]) clearInterval(timer);
    }, 55);
  }

  function showResult(data) {
    const n = data.inputs;
    revealScore(data.score);
    $("result-text").textContent = `${n.bat_team} are predicted to score ${data.score} against ${n.bowl_team}.`;
    $("s-bat").textContent = n.bat_team;
    $("s-bowl").textContent = n.bowl_team;
    $("s-venue").textContent = n.venue;
    $("s-pair").textContent = `${n.batsman} facing ${n.bowler}`;
    $("summary").hidden = false;
    if (window.matchMedia("(max-width: 860px)").matches) {
      $("tiles").scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "center" });
    }
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();

    if (submit.dataset.retry) {
      delete submit.dataset.retry;
      clearErrors();
      submit.disabled = true;
      submit.textContent = "Loading options…";
      return loadOptions();
    }

    clearErrors();
    const values = Object.fromEntries(FIELDS.map((f) => [f, $(f).value.trim()]));
    const errors = validate(values);
    if (Object.keys(errors).length) {
      Object.entries(errors).forEach(([k, v]) => showFieldError(k, v));
      return;
    }

    submit.disabled = true;
    submit.textContent = "Predicting…";
    try {
      const res = await fetch("/api/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(values),
      });
      const data = await res.json();
      if (res.status === 422 && data.errors) {
        Object.entries(data.errors).forEach(([k, v]) => showFieldError(k, v));
      } else if (!res.ok) {
        showFormError("The prediction service returned an error. Try again in a moment.");
      } else {
        showResult(data);
      }
    } catch {
      showFormError("Couldn’t reach the prediction service. Check your connection and try again.");
    } finally {
      submit.disabled = false;
      submit.textContent = "Predict score";
    }
  });

  // A team can’t play itself: hide the chosen team from the other dropdown.
  ["bat_team", "bowl_team"].forEach((id) => {
    $(id).addEventListener("change", () => {
      const other = id === "bat_team" ? "bowl_team" : "bat_team";
      [...$(other).options].forEach((o) => (o.hidden = o.value !== "" && o.value === $(id).value));
    });
  });

  loadOptions();
})();
