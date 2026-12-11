// =====================================================
// MEDCARE AI ASSISTANT
// =====================================================

const aiInput = document.getElementById("aiInput");
const aiMessages = document.getElementById("aiMessages");
const sendAIButton = document.getElementById("sendAIButton");


// =====================================================
// SEND MESSAGE
// =====================================================

async function sendAIMessage() {

    const message = aiInput.value.trim();

    if (!message) {
        return;
    }

    addUserMessage(message);

    aiInput.value = "";

    sendAIButton.disabled = true;
    sendAIButton.innerHTML = "Thinking...";

    const typingId = showTypingIndicator();

    try {

        const response = await fetch("/ai-assistant", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                message: message
            })
        });


        const data = await response.json();

        removeTypingIndicator(typingId);


        if (response.ok && data.success) {

            addAIMessage(data.response);

        } else {

            addAIMessage(
                data.response ||
                "Sorry, I couldn't process your question right now."
            );

        }

    } catch (error) {

        console.error("MedCare AI Error:", error);

        removeTypingIndicator(typingId);

        addAIMessage(
            "Sorry, I couldn't connect to MedCare AI right now. Please try again."
        );

    } finally {

        sendAIButton.disabled = false;
        sendAIButton.innerHTML = "Send ➤";

        aiInput.focus();
    }
}


// =====================================================
// ADD USER MESSAGE
// =====================================================

function addUserMessage(message) {

    const wrapper = document.createElement("div");

    wrapper.className = "ai-message user";


    const bubble = document.createElement("div");

    bubble.className = "message-bubble";


    const name = document.createElement("span");

    name.className = "message-name";

    name.textContent = "You";


    const content = document.createElement("div");

    content.textContent = message;


    bubble.appendChild(name);

    bubble.appendChild(content);

    wrapper.appendChild(bubble);

    aiMessages.appendChild(wrapper);


    scrollToBottom();
}


// =====================================================
// ADD AI MESSAGE
// =====================================================

function addAIMessage(message) {

    const wrapper = document.createElement("div");

    wrapper.className = "ai-message ai";


    const bubble = document.createElement("div");

    bubble.className = "message-bubble";


    const name = document.createElement("span");

    name.className = "message-name";

    name.textContent = "🤖 MedCare AI";


    const content = document.createElement("div");

    content.innerHTML = formatAIResponse(message);


    bubble.appendChild(name);

    bubble.appendChild(content);

    wrapper.appendChild(bubble);

    aiMessages.appendChild(wrapper);


    scrollToBottom();
}


// =====================================================
// FORMAT AI RESPONSE
// =====================================================

function formatAIResponse(text) {

    if (!text) {
        return "";
    }


    let safeText = escapeHTML(text);


    // Bold
    safeText = safeText.replace(
        /\*\*(.*?)\*\*/g,
        "<strong>$1</strong>"
    );


    // Headings
    safeText = safeText.replace(
        /^###\s+(.*)$/gm,
        "<strong>$1</strong>"
    );


    safeText = safeText.replace(
        /^##\s+(.*)$/gm,
        "<strong>$1</strong>"
    );


    // Bullet points
    safeText = safeText.replace(
        /^[\-\*]\s+(.*)$/gm,
        "• $1"
    );


    // Numbered lists
    safeText = safeText.replace(
        /^(\d+)\.\s+(.*)$/gm,
        "$1. $2"
    );


    // New lines
    safeText = safeText.replace(
        /\n/g,
        "<br>"
    );


    return safeText;
}


// =====================================================
// ESCAPE HTML
// =====================================================

function escapeHTML(text) {

    const div = document.createElement("div");

    div.textContent = text;

    return div.innerHTML;
}


// =====================================================
// TYPING INDICATOR
// =====================================================

function showTypingIndicator() {

    const id = "typing-" + Date.now();


    const wrapper = document.createElement("div");

    wrapper.className = "ai-message ai";

    wrapper.id = id;


    const bubble = document.createElement("div");

    bubble.className = "message-bubble";


    const name = document.createElement("span");

    name.className = "message-name";

    name.textContent = "🤖 MedCare AI";


    const typing = document.createElement("div");

    typing.className = "typing";


    typing.innerHTML = `
        <span></span>
        <span></span>
        <span></span>
    `;


    bubble.appendChild(name);

    bubble.appendChild(typing);

    wrapper.appendChild(bubble);

    aiMessages.appendChild(wrapper);


    scrollToBottom();


    return id;
}


// =====================================================
// REMOVE TYPING INDICATOR
// =====================================================

function removeTypingIndicator(id) {

    const element = document.getElementById(id);

    if (element) {
        element.remove();
    }
}


// =====================================================
// QUICK QUESTIONS
// =====================================================

function askQuickQuestion(question) {

    aiInput.value = question;

    sendAIMessage();
}


// =====================================================
// ENTER KEY
// =====================================================

aiInput.addEventListener(
    "keydown",
    function(event) {

        if (
            event.key === "Enter" &&
            !event.shiftKey
        ) {

            event.preventDefault();

            sendAIMessage();
        }
    }
);


// =====================================================
// SCROLL TO BOTTOM
// =====================================================

function scrollToBottom() {

    aiMessages.scrollTop =
        aiMessages.scrollHeight;
}


// =====================================================
// INITIALIZE
// =====================================================

document.addEventListener(
    "DOMContentLoaded",
    function() {

        if (aiInput) {
            aiInput.focus();
        }

        if (aiMessages) {
            scrollToBottom();
        }

    }
);