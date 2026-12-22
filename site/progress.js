// Keep the original browser keys. The portable format uses one key per
// completion so checking a box never replaces another tab's entire list.
window.practiceProgress = (() => {
  const draft = /^dp(?:Py|Js|Java|Cpp|Custom):[1-9]\d*$/;
  const completion = /^dpDone:[1-9]\d*$/;
  const offline = document.getElementById("offline-progress");
  const done = () => JSON.parse(localStorage.getItem("dpDone") || "{}");
  const pendingKey = "patternsPending";
  const pending = () => JSON.parse(localStorage.getItem(pendingKey) || "{}");
  let timer, saving, blocked = false;

  function warn(message) {
    const show = () => {
      let alert = document.getElementById("progress-error");
      if (!alert) {
        alert = document.createElement("div");
        alert.id = "progress-error";
        alert.setAttribute("role","alert");
        alert.style.cssText = "position:fixed;bottom:12px;left:12px;right:12px;z-index:9999;background:#772525;color:white;padding:12px";
        document.body.append(alert);
      }
      alert.textContent = message;
    };
    if (document.body) show();
    else addEventListener("DOMContentLoaded",show);
  }

  function snapshot() {
    const entries = {};
    for (const [id,on] of Object.entries(done())) {
      if (on && completion.test("dpDone:"+id)) entries["dpDone:"+id] = true;
    }
    for (const key of Object.keys(localStorage)) {
      if (draft.test(key)) entries[key] = localStorage.getItem(key);
    }
    return entries;
  }

  function validate(data) {
    const entries = data?.entries;
    if (data?.version !== 1 || !entries || typeof entries !== "object" || Array.isArray(entries)) return false;
    return Object.entries(entries).every(([key,value]) => {
      if (completion.test(key)) return value === true;
      if (!draft.test(key) || typeof value !== "string") return false;
      if (!key.startsWith("dpCustom:")) return true;
      const fields = JSON.parse(value);
      return Array.isArray(fields) && fields.every(v => typeof v === "string");
    });
  }

  function apply(entries) {
    const previous = snapshot();
    function write(values) {
      const checks = {};
      for (const key of Object.keys(previous)) {
        if (draft.test(key) && !Object.hasOwn(values,key)) localStorage.removeItem(key);
      }
      for (const [key,value] of Object.entries(values)) {
        if (completion.test(key)) checks[key.slice(7)] = 1;
        else localStorage.setItem(key,value);
      }
      localStorage.setItem("dpDone",JSON.stringify(checks));
    }
    try { write(entries); }
    catch (error) {
      for (const key of Object.keys(entries)) {
        if (!Object.hasOwn(previous,key)) localStorage.removeItem(key);
      }
      write(previous);
      throw error;
    }
  }

  // Only queue keys. Read their latest values when sending, including resets.
  function queue(keys) {
    // A static server may share the launcher's address between updates.
    if (!keys.length || (!offline && !localStorage.getItem("patternsMigrated"))) return;
    const changes = pending();
    for (const key of keys) changes[key] = (changes[key] || 0) + 1;
    localStorage.setItem(pendingKey,JSON.stringify(changes));
    if (!offline) return;
    clearTimeout(timer);
    timer = setTimeout(flush,300);
  }

  async function flush() {
    if (!offline || blocked) return;
    if (saving) return saving.then(ok => ok && flush());
    const changes = pending(), keys = Object.keys(changes);
    if (!keys.length) return true;
    const checks = done();
    const body = JSON.stringify(Object.fromEntries(keys.map(key => [key,completion.test(key)
      ? (checks[key.slice(7)] ? true : null) : localStorage.getItem(key)])));
    saving = fetch("/progress", {
      method:"POST", body, keepalive:new Blob([body]).size < 60000,
      headers:{"Content-Type":"application/json","X-Local-Judge":document.querySelector('meta[name="local-judge-token"]').content}
    }).then(response => {
      if (!response.ok) throw Error();
      const next = pending();
      for (const key of keys) if (next[key] === changes[key]) delete next[key];
      localStorage.setItem(pendingKey,JSON.stringify(next));
      document.getElementById("progress-error")?.remove();
      return true;
    }).catch(() => {
      warn("Offline file not updated. Changes are in this browser. Reopen the launcher to retry or export a backup.");
      return false;
    }).finally(() => { saving = null; });
    return saving;
  }

  if (offline) {
    try {
      const data = JSON.parse(offline.textContent);
      if (!validate(data)) throw Error();
      const local = snapshot(), entries = data.entries;
      const dirty = new Set(Object.keys(pending()));
      if (!localStorage.getItem("patternsMigrated")) {
        for (const key of Object.keys(local)) if (!Object.hasOwn(entries,key)) dirty.add(key);
      }
      for (const key of dirty) {
        if (Object.hasOwn(local,key)) entries[key] = local[key];
        else delete entries[key];
      }
      apply(entries);
      queue([...dirty]);
      localStorage.setItem("patternsMigrated","1");
      addEventListener("pagehide",flush);
      document.addEventListener("visibilitychange",() => { if (document.hidden) flush(); });
    } catch {
      blocked = true;
      warn("Cannot restore progress.json. The file was left untouched. Check the file and browser storage.");
    }
  }

  function save(key,value) {
    try {
      if (value === null) localStorage.removeItem(key);
      else localStorage.setItem(key,value);
      if (draft.test(key)) queue([key]);
    } catch { warn("Browser storage unavailable or full. Your latest changes may not be saved."); }
  }
  function check(id,on) {
    try {
      const checks = done();
      if (on) checks[id] = 1;
      else delete checks[id];
      localStorage.setItem("dpDone",JSON.stringify(checks));
      queue(["dpDone:"+id]);
    } catch { warn("Could not save progress. Check browser storage."); }
  }

  addEventListener("DOMContentLoaded",() => {
    const file = document.getElementById("progress-file");
    if (!file) return;
    const status = document.getElementById("progress-status");
    if (offline && !blocked) status.textContent = "Offline autosave · ~/.patterns-site/progress.json";
    document.getElementById("export-progress").onclick = () => {
      try {
        const data = JSON.stringify({version:1,entries:snapshot()},null,2);
        const link = document.createElement("a");
        link.href = URL.createObjectURL(new Blob([data],{type:"application/json"}));
        link.download = "patterns-progress-"+new Date().toISOString().slice(0,10)+".json";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href),30000);
      } catch { status.textContent = "Export failed. Check browser storage."; }
    };
    document.getElementById("import-progress").onclick = () => file.click();
    file.onchange = async () => {
      const selected = file.files[0];
      file.value = "";
      if (!selected) return;
      try {
        if (selected.size > 16*1024*1024) throw Error();
        const data = JSON.parse(await selected.text());
        if (!validate(data)) throw Error();
        const local = snapshot(), entries = data.entries;
        const keys = Object.keys(entries).filter(k => local[k] !== entries[k]);
        const conflicts = keys.filter(k => Object.hasOwn(local,k));
        if (!keys.length) { status.textContent = "No new progress to import."; return; }
        if (conflicts.length && !confirm("Replace "+conflicts.length+" conflicting code or input drafts? Cancel to leave all progress unchanged.")) return;
        apply({...local,...entries});
        queue(keys);
        status.textContent = "Imported "+keys.length+" changes. Refresh any other open practice tabs.";
        await flush();
      } catch { status.textContent = "Import failed. Choose a valid Patterns JSON backup under 16 MB and check browser storage."; }
    };
  });
  return {save,check};
})();
