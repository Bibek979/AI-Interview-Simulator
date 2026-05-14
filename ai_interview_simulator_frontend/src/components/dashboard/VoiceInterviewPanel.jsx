import React, { useEffect, useRef, useState } from 'react';
import './VoiceInterviewPanel.css';
import { getTranscriptionWebSocketUrl } from './dashboardApi';

export default function VoiceInterviewPanel({
    question,
    topic,
    questionIndex,
    totalQuestions,
    isSubmitting,
    onSubmitTranscript,
}) {
    const mediaRecorderRef = useRef(null);
    const socketRef = useRef(null);
    const streamRef = useRef(null);
    const finalizeTimeoutRef = useRef(null);
    const [isRecording, setIsRecording] = useState(false);
    const [isFinalizing, setIsFinalizing] = useState(false);
    const [recordingError, setRecordingError] = useState('');
    const [elapsedSeconds, setElapsedSeconds] = useState(0);
    const [statusMessage, setStatusMessage] = useState('Preparing microphone and transcription stream...');
    const [liveTranscript, setLiveTranscript] = useState('');
    const [finalTranscript, setFinalTranscript] = useState('');

    const closeSocketIfOpen = () => {
        if (socketRef.current && socketRef.current.readyState === WebSocket.OPEN) {
            socketRef.current.close();
        }
    };

    const stopStreamTracks = () => {
        if (streamRef.current) {
            streamRef.current.getTracks().forEach((track) => track.stop());
        }
    };

    useEffect(() => {
        let timerId = null;

        const startRecording = async () => {
            if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
                setRecordingError('Your browser does not support voice recording. You can still continue.');
                return;
            }

            try {
                const wsUrl = getTranscriptionWebSocketUrl();
                const socket = new WebSocket(wsUrl);
                socketRef.current = socket;

                socket.onopen = () => {
                    setStatusMessage('Streaming audio every 2 seconds. Speak naturally and stop when done.');
                };

                socket.onmessage = (event) => {
                    try {
                        const data = JSON.parse(event.data);
                        if (typeof data.text === 'string' && data.text.trim()) {
                            setLiveTranscript(data.text);
                            setFinalTranscript(data.text);

                            if (data.is_final === true) {
                                setIsFinalizing(false);
                                setStatusMessage('Final transcript ready. Review and submit answer.');
                                if (finalizeTimeoutRef.current) {
                                    window.clearTimeout(finalizeTimeoutRef.current);
                                    finalizeTimeoutRef.current = null;
                                }
                                closeSocketIfOpen();
                                stopStreamTracks();
                            }
                        } else if (typeof data.delta === 'string' && data.delta.trim()) {
                            setLiveTranscript((previous) => `${previous} ${data.delta}`.trim());
                            setFinalTranscript((previous) => `${previous} ${data.delta}`.trim());
                        }

                        if (typeof data.error === 'string' && data.error.trim()) {
                            setRecordingError(data.error);
                            setIsFinalizing(false);
                            if (finalizeTimeoutRef.current) {
                                window.clearTimeout(finalizeTimeoutRef.current);
                                finalizeTimeoutRef.current = null;
                            }
                        }
                    } catch {
                        // Ignore malformed websocket messages.
                    }
                };

                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                streamRef.current = stream;

                const recorder = new MediaRecorder(stream);
                mediaRecorderRef.current = recorder;

                recorder.ondataavailable = (event) => {
                    if (event.data.size > 0 && socketRef.current?.readyState === WebSocket.OPEN) {
                        event.data.arrayBuffer().then((buffer) => {
                            if (socketRef.current?.readyState === WebSocket.OPEN) {
                                socketRef.current.send(buffer);
                            }
                        }).catch(() => {
                            setRecordingError('Could not stream one of the audio chunks.');
                        });
                    }
                };

                recorder.onstart = () => {
                    setIsRecording(true);
                    setIsFinalizing(false);
                    setStatusMessage('Streaming audio every 2 seconds. Speak naturally and stop when done.');
                    setElapsedSeconds(0);
                    timerId = window.setInterval(() => {
                        setElapsedSeconds((currentValue) => currentValue + 1);
                    }, 1000);
                };

                recorder.onstop = () => {
                    if (timerId) {
                        window.clearInterval(timerId);
                    }

                    setIsRecording(false);
                    setStatusMessage('Recording stopped. Finalizing transcript...');
                };

                recorder.start(2000);
            } catch {
                setRecordingError('Microphone access is required to record your answer.');
            }
        };

        startRecording();

        return () => {
            if (timerId) {
                window.clearInterval(timerId);
            }

            if (finalizeTimeoutRef.current) {
                window.clearTimeout(finalizeTimeoutRef.current);
                finalizeTimeoutRef.current = null;
            }

            if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
                mediaRecorderRef.current.stop();
            }

            closeSocketIfOpen();
            stopStreamTracks();
        };
    }, []);

    const handleFinishRecording = () => {
        if (!mediaRecorderRef.current || mediaRecorderRef.current.state !== 'recording') {
            return;
        }

        mediaRecorderRef.current.stop();

        if (socketRef.current && socketRef.current.readyState === WebSocket.OPEN) {
            setIsFinalizing(true);
            setStatusMessage('Recording stopped. Finalizing transcript...');
            socketRef.current.send(JSON.stringify({ event: 'end' }));

            finalizeTimeoutRef.current = window.setTimeout(() => {
                setIsFinalizing(false);
                setStatusMessage('Recording stopped. Review transcript and submit answer.');
                closeSocketIfOpen();
                stopStreamTracks();
            }, 4000);
            return;
        }

        setStatusMessage('Recording stopped. Review transcript and submit answer.');
        stopStreamTracks();
    };

    const handleSubmitTranscript = () => {
        const transcript = finalTranscript.trim();
        if (!transcript) {
            setRecordingError('Transcript is empty. Record a response before submitting.');
            return;
        }

        setRecordingError('');
        onSubmitTranscript({ transcript });
    };

    return (
        <section className="interview-card">
            <div className="interview-header">
                <div>
                    <p className="section-label">Step 2</p>
                    <h2>Answer question {questionIndex + 1} of {totalQuestions}</h2>
                </div>
                <div className={`recording-indicator ${isRecording ? 'active' : ''}`}>
                    <span className="recording-dot" />
                    {isRecording ? 'Recording' : 'Preparing'}
                </div>
            </div>

            <div className="voice-animation" aria-hidden="true">
                <span />
                <span />
                <span />
                <span />
                <span />
            </div>

            <div className="question-panel">
                <p className="question-label">Backend question</p>
                <h3>{question}</h3>
            </div>

            <div className="topics-row">
                <span className="topic-pill">{topic}</span>
            </div>

            <div className="recording-meta">
                <span>{elapsedSeconds}s elapsed</span>
                <span>{statusMessage || 'Recording starts automatically.'}</span>
            </div>

            <div className="question-panel">
                <p className="question-label">Live transcript</p>
                <h3>{liveTranscript || 'Transcript will appear here as you speak...'}</h3>
            </div>

            {recordingError && <div className="recording-warning">{recordingError}</div>}

            <button
                type="button"
                className="primary-action"
                onClick={handleFinishRecording}
                disabled={isSubmitting || !isRecording}
            >
                Stop recording
            </button>

            <button
                type="button"
                className="primary-action"
                onClick={handleSubmitTranscript}
                disabled={isSubmitting || isRecording || isFinalizing}
            >
                {isSubmitting ? 'Submitting answer...' : 'Submit transcript and continue'}
            </button>
        </section>
    );
}