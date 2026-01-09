let lastSpokenAlert = "";
let alertCooldown = false;

function speakAlert(text) {
  if (!window.speechSynthesis) return;

  if (alertCooldown || text === lastSpokenAlert) return;

  const msg = new SpeechSynthesisUtterance(text);
  msg.lang = "en-US";
  msg.rate = 1;
  msg.volume = 1;

  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(msg);

  lastSpokenAlert = text;
  alertCooldown = true;

  setTimeout(() => {
    alertCooldown = false;
  }, 5000);
}

async function pollDetection() {
  try {
    const res = await fetch("/api/detection/latest_detection");
    const data = await res.json();

    if (data.alert?.alert_triggered) {
      speakAlert(data.alert.message);
    }

  } catch (err) {
    console.error("Detection polling failed", err);
  }
}

// Poll every second
setInterval(pollDetection, 1000);
