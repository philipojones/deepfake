// popup.js
const apiUrl = 'http://localhost:8000/api/check_link';  // Update if deployed

document.getElementById('checkButton').addEventListener('click', () => {
  const url = document.getElementById('urlInput').value;
  if (url) fetchResults(url);
});

// Load stored results if available (from context menu)
chrome.storage.local.get('checkResults', (data) => {
  if (data.checkResults) {
    displayResults(data.checkResults);
    chrome.storage.local.remove('checkResults');  // Clear after display
  }
});

function fetchResults(url) {
  fetch(apiUrl, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url })
  })
  .then(response => response.json())
  .then(displayResults)
  .catch(error => displayError(error.message));
}

function displayResults(data) {
  const resultsDiv = document.getElementById('results');
  resultsDiv.innerHTML = `
    <h3>Results for ${data.url}</h3>
    <p><strong>Basic Domain:</strong> ${data.basic.domain}</p>
    <p><strong>MCPS Risky:</strong> ${data.mcps_verdict.is_risky ? 'Yes' : 'No'} (Score: ${(data.mcps_verdict.risk_score * 100).toFixed(2)}%)</p>
    <p><strong>Reasons:</strong> ${data.mcps_verdict.reasons.join(', ') || 'None'}</p>
    ${data.ai_verdict ? `
      <p><strong>AI Risky:</strong> ${data.ai_verdict.is_risky ? 'Yes' : 'No'} (Score: ${(data.ai_verdict.risk_score * 100).toFixed(2)}%)</p>
      <p><strong>Confidence:</strong> ${(data.ai_verdict.confidence * 100).toFixed(2)}%</p>
    ` : `<p><strong>AI Error:</strong> ${data.ai_error}</p>`}
  `;
}

function displayError(error) {
  document.getElementById('results').innerHTML = `<p style="color: red;">Error: ${error}</p>`;
}