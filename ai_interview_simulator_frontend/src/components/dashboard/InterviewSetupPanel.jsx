import React, { useMemo, useState } from 'react';
import './InterviewSetupPanel.css';

const DEFAULT_TOPICS = [
    'Data Structures',
    'JavaScript',
    'React',
    'System Design',
    'Behavioral Questions',
    'SQL',
];

export default function InterviewSetupPanel({ initialTopics = [], isSubmitting, onSubmit }) {
    const initialTopic = initialTopics[0] || '';
    const [selectedTopic, setSelectedTopic] = useState(initialTopic);
    const [customTopic, setCustomTopic] = useState(initialTopic);

    const availableTopics = useMemo(() => DEFAULT_TOPICS, []);

    const selectTopic = (topic) => {
        setSelectedTopic(topic);
        setCustomTopic(topic);
    };

    const handleSubmit = (event) => {
        event.preventDefault();

        const topic = customTopic.trim() || selectedTopic.trim();
        onSubmit(topic);
    };

    return (
        <section className="setup-card">
            <div className="setup-copy">
                <p className="section-label">Step 1</p>
                <h2>Choose interview topic</h2>
                <p>Pick one topic. The backend will generate a 5-question voice interview.</p>
            </div>

            <form className="setup-form" onSubmit={handleSubmit}>
                <div className="topic-grid">
                    {availableTopics.map((topic) => (
                        <button
                            type="button"
                            key={topic}
                            className={`topic-chip ${selectedTopic === topic ? 'active' : ''}`}
                            onClick={() => selectTopic(topic)}
                        >
                            {topic}
                        </button>
                    ))}
                </div>

                <label className="custom-topic-field" htmlFor="custom-topics">
                    <span>Custom topic</span>
                    <textarea
                        id="custom-topics"
                        value={customTopic}
                        onChange={(event) => setCustomTopic(event.target.value)}
                        placeholder="Type one topic, for example: DBMS"
                    />
                </label>

                <button
                    type="submit"
                    className="primary-action"
                    disabled={isSubmitting || (!customTopic.trim() && !selectedTopic.trim())}
                >
                    {isSubmitting ? 'Starting interview...' : 'Start interview'}
                </button>
            </form>
        </section>
    );
}