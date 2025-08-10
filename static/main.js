// static/main.js
document.getElementById('urlForm').addEventListener('submit', async (e) => {
    e.preventDefault();

    // Get the URL input
    const urlInput = document.getElementById('urlInput').value;
    
    // Clear previous results
    document.getElementById('basicResults').innerHTML = '';
    document.getElementById('mcpsResults').innerHTML = '';
    document.getElementById('aiResults').innerHTML = '';

    try {
        // Make POST request to /api/check_link
        const response = await fetch('/api/check_link', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: urlInput })
        });

        if (!response.ok) {
            throw new Error(`HTTP error! Status: ${response.status}`);
        }

        const data = await response.json();

        // Handle errors from the API
        if (data.error) {
            document.getElementById('results').innerHTML = `<p style="color: red;">Error: ${data.error}</p>`;
            return;
        }

        // Display Basic Checks
        const basicResults = document.getElementById('basicResults');
        basicResults.innerHTML = `
            <h4>Basic Checks</h4>
            <p><strong>URL:</strong> ${data.url}</p>
            <p><strong>Domain:</strong> ${data.basic.domain}</p>
            <p><strong>Path:</strong> ${data.basic.path}</p>
            <p><strong>Signals:</strong> ${data.basic.signals.join(', ') || 'None'}</p>
        `;

        // Display MCPS Verdict
        const mcpsResults = document.getElementById('mcpsResults');
        mcpsResults.innerHTML = `
            <h4>Monte Carlo Phishing Simulation (MCPS) Verdict</h4>
            <p><strong>Is Risky:</strong> ${data.mcps_verdict.is_risky ? 'Yes' : 'No'}</p>
            <p><strong>Risk Score:</strong> ${(data.mcps_verdict.risk_score * 100).toFixed(2)}%</p>
            <p><strong>Reasons:</strong> ${data.mcps_verdict.reasons.join(', ') || 'None'}</p>
            <p><strong>Matched Suspicious Domains:</strong> ${data.mcps_verdict.matched_suspicious_domains.join(', ') || 'None'}</p>
        `;

        // Display AI Verdict or Error
        const aiResults = document.getElementById('aiResults');
        if (data.ai_verdict) {
            aiResults.innerHTML = `
                <h4>AI Verdict</h4>
                <p><strong>Is Risky:</strong> ${data.ai_verdict.is_risky ? 'Yes' : 'No'}</p>
                <p><strong>Risk Score:</strong> ${(data.ai_verdict.risk_score * 100).toFixed(2)}%</p>
                <p><strong>Reasons:</strong> ${data.ai_verdict.reasons.join(', ') || 'None'}</p>
                <p><strong>Matched Suspicious Domains:</strong> ${data.ai_verdict.matched_suspicious_domains.join(', ') || 'None'}</p>
                <p><strong>Confidence:</strong> ${(data.ai_verdict.confidence * 100).toFixed(2)}%</p>
            `;
        } else {
            aiResults.innerHTML = `
                <h4>AI Verdict</h4>
                <p><strong>Error:</strong> ${data.ai_error}</p>
            `;
        }
    } catch (error) {
        document.getElementById('results').innerHTML = `<p style="color: red;">Error: ${error.message}</p>`;
    }
});