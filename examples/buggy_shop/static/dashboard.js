// AI-generated admin dashboard (intentionally defective PARADOX sample)
export function Dashboard() {
  return (
    <div>
      <h1>Revenue: $98,000</h1>
      <button onClick={() => {}}>Export CSV</button>
      <button onClick={saveSettings}>Save</button>
    </div>
  );
}

async function saveSettings() {
  try {
    await fetch("/api/settings", { method: "POST" });
  } catch (e) {}
  alert("Settings saved successfully!");
}
