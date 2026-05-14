import React, { useState } from 'react';
import './SignUp.css';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;

export default function SignUp({ onSuccess }) {
    const [formData, setFormData] = useState({
        fullName: '',
        username: '',
        email: '',
        password: ''
    });
    const [error, setError] = useState('');
    const [isSubmitting, setIsSubmitting] = useState(false);

    const handleChange = (e) => {
        const { name, value } = e.target;
        setFormData(prev => ({
            ...prev,
            [name]: value
        }));
    };

    const handleSubmit = async (e) => {
        e.preventDefault();

        if (!formData.fullName.trim() || !formData.username.trim() || !formData.email.trim() || !formData.password.trim()) {
            setError('All fields are required.');
            return;
        }

        setError('');
        setIsSubmitting(true);

        try {
            if (!API_BASE_URL) {
                setError('Missing VITE_API_BASE_URL. Add it to your frontend .env file.');
                return;
            }

            const response = await fetch(`${API_BASE_URL}/auth/signup`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    fullName: formData.fullName.trim(),
                    username: formData.username.trim(),
                    email: formData.email.trim(),
                    password: formData.password,
                }),
            });

            const data = await response.json();
            if (!response.ok) {
                setError(data.detail || 'Signup failed. Please try again.');
                return;
            }

            if (data.access_token) {
                localStorage.setItem('accessToken', data.access_token);
            }
            onSuccess(formData.email.trim());
        } catch {
            setError('Unable to connect to backend. Please ensure the backend is running.');
        } finally {
            setIsSubmitting(false);
        }
    };

    return (
        <form onSubmit={handleSubmit}>
                <h2>SIGN UP NOW 👇🏼</h2>
                {error && <p className="signup-error">{error}</p>}
                
                <input
                    type="text"
                    name="fullName"
                    placeholder="Full Name"
                    value={formData.fullName}
                    onChange={handleChange}
                    required
                />
                
                <input
                    type="text"
                    name="username"
                    placeholder="Username"
                    value={formData.username}
                    onChange={handleChange}
                    required
                />
                
                <input
                    type="email"
                    name="email"
                    placeholder="Email"
                    value={formData.email}
                    onChange={handleChange}
                    required
                />
                
                <input
                    type="password"
                    name="password"
                    placeholder="Password"
                    value={formData.password}
                    onChange={handleChange}
                    required
                />
                
                <button type="submit" disabled={isSubmitting} className='sign-up-btn'>
                    {isSubmitting ? 'Creating Account...' : 'Sign Up'}
                </button>
            </form>
    );
}