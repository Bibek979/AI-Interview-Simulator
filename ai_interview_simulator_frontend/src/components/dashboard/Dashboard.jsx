import React, { useEffect, useState } from 'react';
import './Dashboard.css';
import { getCurrentUser, getInterviewResult, startAssessment, submitInterviewAnswer } from './dashboardApi';
import AssessmentResultPanel from './AssessmentResultPanel';
import InterviewSetupPanel from './InterviewSetupPanel';
import VoiceInterviewPanel from './VoiceInterviewPanel';

export default function Dashboard({ user, onLogout }) {
    const [isCheckingSession, setIsCheckingSession] = useState(true);
    const [displayUser, setDisplayUser] = useState(user);
    const [activeStep, setActiveStep] = useState('setup');
    const [topic, setTopic] = useState('');
    const [attemptId, setAttemptId] = useState('');
    const [questions, setQuestions] = useState([]);
    const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
    const [resultData, setResultData] = useState(null);
    const [statusMessage, setStatusMessage] = useState('Select a topic to start your real-time voice interview.');
    const [errorMessage, setErrorMessage] = useState('');
    const [isSubmitting, setIsSubmitting] = useState(false);

    useEffect(() => {
        const verifySession = async () => {
            try {
                const data = await getCurrentUser();
                setDisplayUser(data.email || user);
                localStorage.setItem('userEmail', data.email || user);
            } catch {
                onLogout();
                return;
            } finally {
                setIsCheckingSession(false);
            }
        };

        verifySession();
    }, [onLogout, user]);

    const handleStartAssessment = async (selectedTopics) => {
        const selectedTopic = Array.isArray(selectedTopics)
            ? (selectedTopics[0] || '').trim()
            : String(selectedTopics || '').trim();

        if (!selectedTopic) {
            setErrorMessage('Please select or enter a topic.');
            return;
        }

        setErrorMessage('');
        setStatusMessage('Generating interview questions from the backend...');
        setIsSubmitting(true);

        try {
            const data = await startAssessment(selectedTopic);
            setTopic(selectedTopic);
            setAttemptId(data.attempt_id);
            setQuestions(data.questions || []);
            setCurrentQuestionIndex(0);
            setResultData(null);
            setActiveStep('interview');
            setStatusMessage('Voice capture is active. Answer each question and submit transcript to continue.');
        } catch (error) {
            setErrorMessage(error.message);
            setStatusMessage('Select a topic to start your real-time voice interview.');
        } finally {
            setIsSubmitting(false);
        }
    };

    const handleSubmitTranscript = async ({ transcript }) => {
        if (!attemptId) {
            setErrorMessage('Missing assessment session. Please start again.');
            setActiveStep('setup');
            return;
        }

        setErrorMessage('');
        setStatusMessage('Saving transcript...');
        setIsSubmitting(true);

        try {
            await submitInterviewAnswer(attemptId, {
                question_index: currentQuestionIndex,
                transcript,
            });

            const nextIndex = currentQuestionIndex + 1;
            if (nextIndex < questions.length) {
                setCurrentQuestionIndex(nextIndex);
                setStatusMessage(`Answer submitted. Continue with question ${nextIndex + 1} of ${questions.length}.`);
            } else {
                setStatusMessage('All answers submitted. Generating final evaluation...');
                const result = await getInterviewResult(attemptId);
                setResultData(result);
                setActiveStep('result');
                setStatusMessage('Interview complete. Review your final evaluation below.');
            }
        } catch (error) {
            setErrorMessage(error.message);
            setStatusMessage('Could not submit this answer. Please try again.');
        } finally {
            setIsSubmitting(false);
        }
    };

    const handleResetAssessment = () => {
        setActiveStep('setup');
        setTopic('');
        setAttemptId('');
        setQuestions([]);
        setCurrentQuestionIndex(0);
        setResultData(null);
        setErrorMessage('');
        setStatusMessage('Select a topic to start your real-time voice interview.');
    };

    if (isCheckingSession) {
        return (
            <div className="dashboard-loading">
                <p>Verifying session...</p>
            </div>
        );
    }

    return (
        <div className="dashboard">
            <nav className="navbar">
                <div className="navbar-content">
                    <div>
                        <p className="dashboard-eyebrow">AI Interview Simulator</p>
                        <h1>Interview Simulator</h1>
                    </div>
                    <div className="navbar-actions">
                        <span className="user-info">Logged in as: {displayUser}</span>
                        <button type="button" className="logout-button" onClick={onLogout}>Logout</button>
                    </div>
                </div>
            </nav>

            <main className="main-content">
                <section className="status-banner">
                    <p>{statusMessage}</p>
                    {topic && (
                        <div className="topic-summary">
                            <span className="topic-pill">{topic}</span>
                        </div>
                    )}
                </section>

                {errorMessage && <div className="error-banner">{errorMessage}</div>}

                {activeStep === 'setup' && (
                    <InterviewSetupPanel
                        initialTopics={topic ? [topic] : []}
                        isSubmitting={isSubmitting}
                        onSubmit={handleStartAssessment}
                    />
                )}

                {activeStep === 'interview' && questions.length > 0 && (
                    <VoiceInterviewPanel
                        key={currentQuestionIndex}
                        question={questions[currentQuestionIndex]}
                        topic={topic}
                        questionIndex={currentQuestionIndex}
                        totalQuestions={questions.length}
                        isSubmitting={isSubmitting}
                        onSubmitTranscript={handleSubmitTranscript}
                    />
                )}

                {activeStep === 'result' && resultData && (
                    <AssessmentResultPanel
                        result={resultData}
                        onRestart={handleResetAssessment}
                    />
                )}
            </main>
        </div>
    );
}