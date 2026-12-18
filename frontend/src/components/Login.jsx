import { useState } from "react";

export default function Login({ config, onLogin, onRegister }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const isRegister = mode === "register";
  const storeName = config.store_name || "Storefront";

  async function handleSubmit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");

    try {
      if (isRegister) {
        if (password !== confirmPassword) {
          throw new Error("Passwords do not match");
        }
        await onRegister(username, fullName, password);
      } else {
        await onLogin(username, password);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function switchMode(nextMode) {
    setMode(nextMode);
    setError("");
    setConfirmPassword("");
  }

  function fillDemo() {
    setUsername("alice");
    setPassword("123456");
    setError("");
  }

  return (
    <main className="auth-page">
      <section className="auth-showcase">
        <div className="showcase-inner">
          <span className="eyebrow">Online ordering</span>
          <h1>{storeName}</h1>
          <p>{config.tagline}</p>
          <div className="showcase-points">
            <span>Browse fresh products</span>
            <span>Save your order history</span>
            <span>Live analytics for your store</span>
          </div>
        </div>
      </section>

      <section className="auth-panel">
        <form className="auth-card" onSubmit={handleSubmit}>
          <span className="eyebrow">
            {isRegister ? "Create your account" : "Welcome back"}
          </span>
          <h2>
            {isRegister ? "Start ordering in seconds" : "Sign in to order"}
          </h2>
          <p className="muted">
            {isRegister
              ? "Make an account to browse the catalog and place orders."
              : "Use your account, or create one if you are new here."}
          </p>

          <div className="auth-tabs" role="tablist">
            <button
              type="button"
              className={isRegister ? "" : "active"}
              onClick={() => switchMode("login")}
            >
              Sign in
            </button>
            <button
              type="button"
              className={isRegister ? "active" : ""}
              onClick={() => switchMode("register")}
            >
              Create account
            </button>
          </div>

          <label>
            Username
            <input
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              autoComplete="username"
              required
            />
          </label>

          {isRegister && (
            <label>
              Full name
              <input
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
                autoComplete="name"
                required
              />
            </label>
          )}

          <label>
            Password
            <div className="password-field">
              <input
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete={
                  isRegister ? "new-password" : "current-password"
                }
                required
              />
              <button
                type="button"
                className="link-button"
                onClick={() => setShowPassword((current) => !current)}
              >
                {showPassword ? "Hide" : "Show"}
              </button>
            </div>
          </label>

          {isRegister && (
            <label>
              Confirm password
              <input
                type={showPassword ? "text" : "password"}
                value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)}
                autoComplete="new-password"
                required
              />
            </label>
          )}

          {isRegister && (
            <p className="hint">
              Use at least 8 characters with a letter and a number.
            </p>
          )}
          {error && <p className="error">{error}</p>}

          <button type="submit" className="primary-button" disabled={busy}>
            {busy
              ? "Please wait..."
              : isRegister
                ? "Create account"
                : "Sign in"}
          </button>

          {config.demo_users_enabled && !isRegister && (
            <button
              type="button"
              className="secondary-button"
              onClick={fillDemo}
            >
              Use demo account
            </button>
          )}
        </form>
      </section>
    </main>
  );
}
