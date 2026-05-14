import React from 'react';
import './AssessmentResultPanel.css';

export default function AssessmentResultPanel({ result, onRestart }) {
    const completedAt = result.created_at ? new Date(result.created_at).toLocaleString() : 'Just now';

    return (
        <section className="result-card">
            <div className="result-header">
                <div>
                    <p className="section-label">Step 3</p>
                    <h2>Your assessment result</h2>
                </div>
                <div className="score-badge">
                    <span>Score</span>
                    <strong>{result.score}</strong>
                </div>
            </div>

            <p className="result-summary">{result.feedback}</p>

            <div className="result-details">
                <div>
                    <span>Topic</span>
                    <p>{result.topic}</p>
                </div>
                <div>
                    <span>Strength</span>
                    <p>{result.strength}</p>
                </div>
                <div>
                    <span>Improvement</span>
                    <p>{result.improvement}</p>
                </div>
                <div>
                    <span>Completed</span>
                    <p>{completedAt}</p>
                </div>
            </div>

            <div className="result-actions">
                <button type="button" className="primary-action" onClick={onRestart}>
                    Start another assessment
                </button>
            </div>
        </section>
    );
}