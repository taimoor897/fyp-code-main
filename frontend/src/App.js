import React, { useState } from "react";
import "./App.css";

function App() {
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [urls, setUrls] = useState("");
  const [domain, setDomain] = useState("");
  const [result, setResult] = useState("");
  const [loading, setLoading] = useState(false);

  const handleEmailSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setResult("");

    try {
      const response = await fetch("http://localhost:5000/predict_email", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ subject, body, urls }),
      });

      const data = await response.json();
      setResult(data.result);
    } catch (error) {
      setResult("❌ Error connecting to backend.");
    }
    setLoading(false);
  };

  const handleDomainSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setResult("");

    try {
      const response = await fetch("http://localhost:5000/predict_domain", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ domain }),
      });

      const data = await response.json();
      setResult(data.result);
    } catch (error) {
      setResult("❌ Error connecting to backend.");
    }
    setLoading(false);
  };

  const handleReset = () => {
    setSubject("");
    setBody("");
    setUrls("");
    setDomain("");
    setResult("");
  };

  return (
    <div className="App">
      {/* ===== Header ===== */}
      <header className="header">
        <h1>🚀 AI Powered Phishing Detection</h1>
        <p>Protect yourself from phishing emails and suspicious websites in real-time.</p>
      </header>

      {/* ===== Email Form ===== */}
      <div className="card">
        <form onSubmit={handleEmailSubmit} className="form-section">
          <h3>📧 Check Email</h3>
          <input
            type="text"
            placeholder="Email Subject"
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            required
          />
          <textarea
            placeholder="Email Body"
            value={body}
            onChange={(e) => setBody(e.target.value)}
            rows={5}
            required
          />
          <input
            type="text"
            placeholder="Email URLs (optional)"
            value={urls}
            onChange={(e) => setUrls(e.target.value)}
          />
          <button type="submit">Check Email</button>
        </form>
      </div>

      {/* ===== Domain Form ===== */}
      <div className="card">
        <form onSubmit={handleDomainSubmit} className="form-section">
          <h3>🌐 Check Website Domain</h3>
          <input
            type="text"
            placeholder="Enter website domain (e.g. example.com)"
            value={domain}
            onChange={(e) => setDomain(e.target.value)}
            required
          />
          <button type="submit">Check Domain</button>
        </form>
      </div>

      {/* ===== Results ===== */}
      {loading && <p className="loading">🔄 Checking...</p>}
      {result && <h3 className="result">🔎 Result: {result}</h3>}

      <button className="reset-btn" type="button" onClick={handleReset}>
        Reset
      </button>
    </div>
  );
}

export default App;
