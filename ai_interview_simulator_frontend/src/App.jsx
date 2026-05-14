import React, { useEffect, useState } from 'react';
import { Navigate, Route, Routes, useNavigate } from 'react-router-dom';
import './App.css';
import SignUp from './components/signup/SignUp';
import SignIn from './components/signin/SignIn';
import Dashboard from './components/dashboard/Dashboard';

export default function App() {
  const navigate = useNavigate();
  const [showSignIn, setShowSignIn] = useState(false);
  const [showSignUp, setShowSignUp] = useState(false);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState('User');

  useEffect(() => {
    const storedAuth = localStorage.getItem('isAuthenticated') === 'true';
    const storedUser = localStorage.getItem('userEmail') || localStorage.getItem('username');

    setIsAuthenticated(storedAuth);
    if (storedUser) {
      setUser(storedUser);
    }
  }, []);

  const handleAuthSuccess = (username) => {
    setIsAuthenticated(true);
    setUser(username);
    localStorage.setItem('isAuthenticated', 'true');
    localStorage.setItem('userEmail', username);
    localStorage.removeItem('username');
    setShowSignIn(false);
    setShowSignUp(false);
    navigate('/dashboard');
  };

  const handleLogout = () => {
    setIsAuthenticated(false);
    setUser('User');
    localStorage.removeItem('isAuthenticated');
    localStorage.removeItem('userEmail');
    localStorage.removeItem('username');
    localStorage.removeItem('accessToken');
    navigate('/');
  };

  const HomePage = (
    <>
      {/* Navigation */}
      <nav className="navbar">
        <div className="nav-container">
          <h1 className="logo">AI Interview Simulator</h1>
          <div className="nav-buttons">
            <button className="sign-in-btn"
              onClick={() => setShowSignIn(true)}
            >
              Sign In
            </button>
            <button
              className="sign-in-btn"
              onClick={() => setShowSignUp(true)}
            >
              Sign Up
            </button>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="hero">
        <div className="hero-content">
          <h2 style={{ color: '#000000' }}>Master Your Interviews with AI</h2>
          <p>Practice realistic interview scenarios and get instant feedback to improve your performance</p>

          <button class="button button-item" onClick={() => setShowSignUp(true)}>
            <span class="button-bg">
              <span class="button-bg-layers">
                <span class="button-bg-layer button-bg-layer-1 -purple"></span>
                <span class="button-bg-layer button-bg-layer-2 -turquoise"></span>
                <span class="button-bg-layer button-bg-layer-3 -yellow"></span>
              </span>
            </span>
            <span class="button-inner">
              <span class="button-inner-static">Get Started</span>
              <span class="button-inner-hover">Get Started</span>
            </span>
          </button>
        </div>
      </section>

      {/* Interview Process Section */}
      <section className="interview-process">
        <h3>The Interview Process</h3>
        <div className="process-steps">
          <div className="step">
            <div className="step-number">1</div>
            <h4>Select Topic</h4>
            <p>Choose the topic you want to practice for.</p>
          </div>
          <div className="step">
            <div className="step-number">2</div>
            <h4>Practice Interview</h4>
            <p>Answer AI-generated questions in real-time</p>
          </div>
          <div className="step">
            <div className="step-number">3</div>
            <h4>Receive Feedback</h4>
            <p>Get detailed analysis and improvement suggestions</p>
          </div>
          <div className="step">
            <div className="step-number">4</div>
            <h4>Improve & Retry</h4>
            <p>Take more interviews and track your progress</p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="footer">
        <p>&copy; 2026 AI Interview Simulator. All rights reserved.</p>
      </footer>

      {/* Auth Modals */}
      {showSignIn && (
        <div className="modal" onClick={() => setShowSignIn(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <SignIn onSuccess={handleAuthSuccess} />
            <button className="close-modal-button" onClick={() => setShowSignIn(false)}>Close</button>
          </div>
        </div>
      )}

      {showSignUp && (
        <div className="modal" onClick={() => setShowSignUp(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <SignUp onSuccess={handleAuthSuccess} />
            <button className="close-modal-button" onClick={() => setShowSignUp(false)}>Close</button>
          </div>
        </div>
      )}
    </>
  );

  return (
    <div className="app">
      <Routes>
        <Route path="/" element={HomePage} />
        <Route
          path="/dashboard"
          element={
            isAuthenticated ? (
              <Dashboard user={user} onLogout={handleLogout} />
            ) : (
              <Navigate to="/" replace />
            )
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}