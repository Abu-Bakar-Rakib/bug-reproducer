async function loadSamples() {
  const r = await fetch('/api/samples');
  const d = await r.json();
  const box = document.getElementById('samples');
  box.innerHTML = '';
  d.samples.forEach(s => {
    const b = document.createElement('button');
    b.className = 'chip'; b.textContent = s.title;
    b.onclick = () => { document.getElementById('issue').value = s.text; if (s.repo_url) document.getElementById('repo').value = s.repo_url; };
    box.appendChild(b);
  });
}
loadSamples();

document.getElementById('run').onclick = async () => {
  const issue = document.getElementById('issue').value;
  const url = document.getElementById('url').value;
  const repo = document.getElementById('repo').value;
  const btn = document.getElementById('run');
  btn.textContent = 'Reproducing...'; btn.disabled = true;
  try {
    const r = await fetch('/api/reproduce', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({issue_text: issue, issue_url: url, repo_url: repo})});
    const d = await r.json();
    const res = document.getElementById('result');
    res.style.display = 'block';
    document.getElementById('verdict').textContent = d.reproduced ? '✅ Bug Reproduced: YES' : (d.error ? '❌ Error: ' + d.error : '❌ Bug NOT reproduced');
    document.getElementById('meta').textContent = `Status: ${d.status || '-'} | Confidence: ${d.confidence || 0}% | Related files: ${(d.related_files || []).join(', ')} | LLM used: ${d.used_llm ? 'Yes' : 'No (offline template)'}`;
    document.getElementById('testcode').textContent = d.test_code || '';
    document.getElementById('err').textContent = d.error_line || '(no error line)';
    document.getElementById('out').textContent = d.output || '';
  } catch (e) {
    alert('Request failed: ' + e);
  }
  btn.textContent = 'Reproduce Bug'; btn.disabled = false;
};
