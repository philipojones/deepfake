// background.js
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: "checkLink",
    title: "Check Link with Shield",
    contexts: ["link"]
  });
});

chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId === "checkLink" && info.linkUrl) {
    checkUrl(info.linkUrl);
  }
});

function checkUrl(url) {
  fetch('http://localhost:8000/api/check_link', {  // Update to your API URL if deployed
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url })
  })
  .then(response => response.json())
  .then(data => {
    // Store results and open popup
    chrome.storage.local.set({ checkResults: data }, () => {
      chrome.action.openPopup();
    });
  })
  .catch(error => console.error('Error:', error));
}