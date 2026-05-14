const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;

function getAuthToken() {
    return localStorage.getItem('accessToken');
}

async function readJsonResponse(response, fallbackMessage) {
    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(data.detail || fallbackMessage);
    }

    return data;
}

function requireApiBase() {
    if (!API_BASE_URL) {
        throw new Error('Missing VITE_API_BASE_URL. Add it to your frontend .env file.');
    }
}

function buildHeaders(extraHeaders = {}) {
    const token = getAuthToken();

    if (!token) {
        throw new Error('Session expired. Please sign in again.');
    }

    return {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
        ...extraHeaders,
    };
}

export async function getCurrentUser() {
    requireApiBase();

    const response = await fetch(`${API_BASE_URL}/auth/me`, {
        method: 'GET',
        headers: buildHeaders(),
    });

    return readJsonResponse(response, 'Unable to verify the current session.');
}

export async function startAssessment(topics) {
    requireApiBase();

    const topic = Array.isArray(topics) ? (topics[0] || '').trim() : String(topics || '').trim();
    if (!topic) {
        throw new Error('Please provide a topic to start the interview.');
    }

    const response = await fetch(`${API_BASE_URL}/interviews/start`, {
        method: 'POST',
        headers: buildHeaders(),
        body: JSON.stringify({ topic }),
    });

    return readJsonResponse(response, 'Unable to start the interview assessment.');
}

export async function submitInterviewAnswer(sessionId, payload) {
    requireApiBase();

    const response = await fetch(`${API_BASE_URL}/interviews/${sessionId}/answer`, {
        method: 'POST',
        headers: buildHeaders(),
        body: JSON.stringify(payload),
    });

    return readJsonResponse(response, 'Unable to submit the interview answer.');
}

export async function getInterviewResult(sessionId) {
    requireApiBase();

    const response = await fetch(`${API_BASE_URL}/interviews/${sessionId}/result`, {
        method: 'GET',
        headers: buildHeaders(),
    });

    return readJsonResponse(response, 'Unable to fetch the final interview result.');
}

export function getTranscriptionWebSocketUrl() {
    requireApiBase();
    const token = getAuthToken();
    if (!token) {
        throw new Error('Session expired. Please sign in again.');
    }

    let parsed;
    try {
        parsed = new URL(API_BASE_URL);
    } catch {
        throw new Error('Invalid VITE_API_BASE_URL configuration.');
    }

    const protocol = parsed.protocol === 'https:' ? 'wss:' : 'ws:';
    return `${protocol}//${parsed.host}/ws/transcribe?token=${encodeURIComponent(token)}`;
}