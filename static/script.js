function toggleAI() {
    const chat = document.getElementById("aiChat");

    if (chat.style.display === "block") {
        chat.style.display = "none";
    } else {
        chat.style.display = "block";
    }
}

// =====================================
// MEDCARE GEMINI AI ASSISTANT
// =====================================

async function sendAIMessage() {

    const input = document.getElementById("aiInput");
    const message = input.value.trim();

    if (message === "") {
        return;
    }

    const chatBody = document.getElementById("aiBody");

    // Show user's message
    const userMessage = document.createElement("p");

    userMessage.style.marginBottom = "10px";

    userMessage.innerHTML =
        "<strong>You:</strong> " +
        escapeAIText(message);

    chatBody.appendChild(userMessage);

    // Clear input immediately
    input.value = "";

    // Show thinking message
    const thinkingMessage = document.createElement("p");

    thinkingMessage.id = "aiThinking";

    thinkingMessage.style.marginBottom = "10px";

    thinkingMessage.innerHTML =
        "<strong>🤖 MedCare AI:</strong> " +
        "Thinking... 💭";

    chatBody.appendChild(thinkingMessage);

    chatBody.scrollTop = chatBody.scrollHeight;


    try {

        const response = await fetch(
            "/ai-assistant",
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    message: message
                })
            }
        );


        const data = await response.json();


        // Remove "Thinking..."
        const thinking =
            document.getElementById("aiThinking");

        if (thinking) {
            thinking.remove();
        }


        // Create AI response
        const aiMessage =
            document.createElement("p");

        aiMessage.style.marginBottom = "10px";


        if (data.success) {

            aiMessage.innerHTML =
                "<strong>🤖 MedCare AI:</strong><br>" +
                formatAIResponse(data.response);

        } else {

            aiMessage.innerHTML =
                "<strong>🤖 MedCare AI:</strong><br>" +
                escapeAIText(
                    data.response ||
                    "Sorry, something went wrong."
                );
        }


        chatBody.appendChild(aiMessage);

        chatBody.scrollTop =
            chatBody.scrollHeight;


    } catch (error) {

        console.error(
            "AI Assistant Error:",
            error
        );


        const thinking =
            document.getElementById("aiThinking");

        if (thinking) {
            thinking.remove();
        }


        const errorMessage =
            document.createElement("p");

        errorMessage.style.marginBottom =
            "10px";

        errorMessage.innerHTML =
            "<strong>🤖 MedCare AI:</strong><br>" +
            "Sorry, I couldn't connect to the AI right now. " +
            "Please try again.";

        chatBody.appendChild(
            errorMessage
        );

        chatBody.scrollTop =
            chatBody.scrollHeight;
    }
}


// =====================================
// SAFE AI TEXT DISPLAY
// =====================================

function escapeAIText(text) {

    const div =
        document.createElement("div");

    div.textContent =
        text;

    return div.innerHTML;
}


// =====================================
// FORMAT GEMINI RESPONSE
// =====================================

function formatAIResponse(text) {

    if (!text) {
        return "";
    }


    let safeText =
        escapeAIText(text);


    // Convert Markdown bold
    safeText =
        safeText.replace(
            /\*\*(.*?)\*\*/g,
            "<strong>$1</strong>"
        );


    // Convert Markdown headings
    safeText =
        safeText.replace(
            /^### (.*)$/gm,
            "<strong>$1</strong>"
        );


    safeText =
        safeText.replace(
            /^## (.*)$/gm,
            "<strong>$1</strong>"
        );


    // Convert bullet points
    safeText =
        safeText.replace(
            /^\s*[\*\-]\s+(.*)$/gm,
            "• $1"
        );


    // Convert line breaks
    safeText =
        safeText.replace(
            /\n/g,
            "<br>"
        );


    return safeText;
}
// =====================================
// MEDCARE MEDICINE NOTIFICATIONS
// =====================================

function enableNotifications() {

    if (!("Notification" in window)) {

        alert("Your browser does not support notifications.");

        return;
    }

    Notification.requestPermission().then(function(permission) {

        if (permission === "granted") {

            alert("🔔 Medicine notifications enabled!");

        } else {

            alert("❌ Notifications were not allowed.");

        }

    });

}


// =====================================
// CHECK MEDICINE REMINDERS
// =====================================

function checkMedicineReminder() {

    // Get medicine data from the HTML
    const medicineElement =
        document.getElementById("medicineData");

    if (!medicineElement) {
        return;
    }

    const medicines =
        JSON.parse(medicineElement.textContent);


    const now = new Date();


    const currentDate =
        now.getFullYear() +
        "-" +
        String(now.getMonth() + 1).padStart(2, "0") +
        "-" +
        String(now.getDate()).padStart(2, "0");


    const currentTime =
        String(now.getHours()).padStart(2, "0") +
        ":" +
        String(now.getMinutes()).padStart(2, "0");


    medicines.forEach(function(medicine) {

        if (
            currentDate >= medicine.start &&
            currentDate <= medicine.end &&
            currentTime === medicine.time
        ) {

            const notificationKey =
                medicine.id + "_" +
                currentDate + "_" +
                currentTime;


            const alreadyNotified =
                localStorage.getItem(notificationKey);


            if (!alreadyNotified) {

                showMedicineNotification(
                    medicine.name,
                    medicine.dosage
                );


                localStorage.setItem(
                    notificationKey,
                    "true"
                );

            }

        }

    });

}


// =====================================
// SHOW NOTIFICATION
// =====================================

function showMedicineNotification(name, dosage) {

    if (
        "Notification" in window &&
        Notification.permission === "granted"
    ) {

        new Notification(
            "💊 MedCare Medicine Reminder",
            {
                body:
                    "Time to take " +
                    name +
                    " - " +
                    dosage
            }
        );

    } else {

        alert(
            "💊 MEDICINE REMINDER\n\n" +
            "Medicine: " +
            name +
            "\nDosage: " +
            dosage
        );

    }

}


// =====================================
// CHECK EVERY 10 SECONDS
// =====================================

setInterval(
    checkMedicineReminder,
    10000
);


// Check once when dashboard opens

checkMedicineReminder();