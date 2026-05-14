import React, { useState } from 'react';
import './SignIn.css';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;

export default function SignIn({ onSuccess }) {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [isSubmitting, setIsSubmitting] = useState(false);

    const handleSubmit = async (e) => {
        e.preventDefault();

        if (!email.trim() || !password.trim()) {
            setError('Email and password are required.');
            return;
        }

        setError('');
        setIsSubmitting(true);

        try {
            if (!API_BASE_URL) {
                setError('Missing VITE_API_BASE_URL. Add it to your frontend .env file.');
                return;
            }

            const response = await fetch(`${API_BASE_URL}/auth/login`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    email: email.trim(),
                    password,
                }),
            });

            const data = await response.json();
            if (!response.ok) {
                setError(data.detail || 'Login failed. Please try again.');
                return;
            }

            if (data.access_token) {
                localStorage.setItem('accessToken', data.access_token);
            }
            onSuccess(email.trim());
        } catch {
            setError('Unable to connect to backend. Please ensure the backend is running.');
        } finally {
            setIsSubmitting(false);
        }
    };

    return (
        <div className="signin-container">
            <form onSubmit={handleSubmit}>
                <h2>Sign In</h2>
                
                {error && <p className="error">{error}</p>}
                
                <div className="form-group">
                    <label htmlFor="email">Email</label>
                    <input
                        id="email"
                        type="email"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        required
                    />
                </div>

                <div className="form-group">
                    <label htmlFor="password">Password</label>
                    <input
                        id="password"
                        type="password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        required
                    />
                </div>

                <button type="submit" className='' disabled={isSubmitting}>
                    {isSubmitting ? 'Signing In...' : 'Sign In'}
                </button>
            </form>
        </div>
    );
}