main = {
    ws: null,
    sidebarExpanded: false,

    toggleSidebar: function () {
        const sidebar = document.getElementById('sidebar');
        if (!sidebar) return;

        main.sidebarExpanded = !main.sidebarExpanded;
        if (main.sidebarExpanded) {
            sidebar.classList.add('expanded');
        } else {
            sidebar.classList.remove('expanded');
        }
    },

    // NEW: Helper function to update the UI light
    updateStatus: function (state) {
        const statusContainer = document.querySelector(".header-status");
        if (!statusContainer) return;

        let colorClass = "status-connecting";
        let label = "Connecting";

        if (state === "online") {
            colorClass = "status-online";
            label = "Live";
        } else if (state === "offline") {
            colorClass = "status-offline";
            label = "Offline";
        }

        statusContainer.className = "header-status " + colorClass;
        statusContainer.innerHTML = `
            <span class="status-dot"></span>
            <span class="status-text">${label}</span>
        `;
    },

    init: function () {
        const input = document.getElementById("messageText");

        // Sidebar Init
        const toggleBtn = document.getElementById('sidebarToggle');
        if (toggleBtn) {
            toggleBtn.addEventListener('click', main.toggleSidebar);
        }

        if (!input) return;
        input.focus();

        // Set initial status to connecting
        main.updateStatus("connecting");

        const urlTemplate = new URL(input.getAttribute("url"));
        const url = new URL(window.location.origin);
        url.protocol = urlTemplate.protocol;
        url.pathname = urlTemplate.pathname;

        main.ws = new WebSocket(url);

        main.ws.onopen = function (event) {
            console.log("Connected to SEQAM Console");
            main.updateStatus("online"); // UPDATE STATUS
            main.ws.send(JSON.stringify({ "component_type": "chat", "component_name": "lab" }));
        };

        main.ws.onclose = main.ws.onerror = function (event) {
            main.updateStatus("offline"); // UPDATE STATUS
            main.showMessage({
                "text": "Connection with the server is lost. Please refresh the page.",
                "error": 1,
                "sender": "seqam-api"
            });
        };

        main.ws.onmessage = function (event) {
            try {
                main.showMessage(JSON.parse(event.data));
            } catch (e) {
                console.error("Error parsing message:", event.data);
            }
        };
    },

    showMessage: function (message) {
        const container = document.getElementById('messages-container');
        if (!container) return;

        const bubble = document.createElement('div');
        bubble.classList.add('msg-bubble');

        const isMe = message.sender === 'me';
        if (isMe) {
            bubble.classList.add('me');
        } else if (message.error === 1) {
            bubble.classList.add('error');
        } else {
            bubble.classList.add('other');
        }

        if (message.error !== 1) {
            const senderSpan = document.createElement('div');
            senderSpan.classList.add('msg-sender');
            senderSpan.textContent = isMe ? 'Me' : message.sender;
            bubble.appendChild(senderSpan);
        }

        const textNode = document.createTextNode(message.text);
        bubble.appendChild(textNode);
        container.appendChild(bubble);

        const mainArea = document.getElementById("main");
        if (mainArea) {
            mainArea.scrollTop = mainArea.scrollHeight;
        }
    },

    sendMessage: function (event) {
        if (event) event.preventDefault();
        const input = document.getElementById("messageText");
        const text = input.value.trim();
        if (text === "") return;

        main.showMessage({ "text": text, "error": 0, "sender": "me" });

        if (main.ws && main.ws.readyState === WebSocket.OPEN) {
            main.ws.send(text);
        } else {
            main.showMessage({
                "text": "Transmission Failed: Socket is not connected.",
                "error": 1,
                "sender": "seqam-api"
            });
        }
        input.value = '';
        input.focus();
    }
};