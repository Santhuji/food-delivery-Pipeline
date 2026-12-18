import { useEffect, useState } from "react";
import {
  createOrder,
  getCatalog,
  getConfig,
  getMe,
  getOrders,
  login,
  register,
} from "./api";
import Cart from "./components/Cart";
import Catalog from "./components/Catalog";
import Login from "./components/Login";
import Orders from "./components/Orders";

const TABS = [
  ["catalog", "Catalog"],
  ["cart", "Cart"],
  ["orders", "Orders"],
];

const DEFAULT_CONFIG = {
  store_name: "Storefront",
  tagline: "Fresh food, delivered to your door.",
  demo_users_enabled: true,
};

export default function App() {
  const [token, setToken] = useState(
    () => localStorage.getItem("food_token") || "",
  );
  const [config, setConfig] = useState(DEFAULT_CONFIG);
  const [user, setUser] = useState(null);
  const [catalog, setCatalog] = useState([]);
  const [orders, setOrders] = useState([]);
  const [cart, setCart] = useState([]);
  const [tab, setTab] = useState("catalog");
  const [deliveryArea, setDeliveryArea] = useState("");
  const [busy, setBusy] = useState(false);
  const [confirmation, setConfirmation] = useState("");
  const [message, setMessage] = useState("");
  const [messageTone, setMessageTone] = useState("error");

  useEffect(() => {
    getConfig().then(setConfig).catch(() => {});
  }, []);

  useEffect(() => {
    if (!token) return;
    Promise.all([getMe(token), getCatalog(), getOrders(token)])
      .then(([profile, items, history]) => {
        setUser(profile);
        setCatalog(items);
        setOrders(history);
      })
      .catch(() => logout());
  }, [token]);

  function applySession(result, successMessage) {
    localStorage.setItem("food_token", result.access_token);
    setToken(result.access_token);
    setMessage(successMessage);
    setMessageTone("success");
  }

  async function handleLogin(username, password) {
    const result = await login(username, password);
    applySession(result, `Welcome back, ${result.user.full_name}.`);
  }

  async function handleRegister(username, fullName, password) {
    const result = await register(username, fullName, password);
    applySession(result, "Account created. You are signed in.");
  }

  function logout() {
    localStorage.removeItem("food_token");
    setToken("");
    setUser(null);
    setCatalog([]);
    setOrders([]);
    setCart([]);
    setConfirmation("");
    setMessage("");
    setMessageTone("error");
  }

  function addToCart(item) {
    setConfirmation("");
    setCart((current) => {
      const existing = current.find(
        (entry) => entry.variant_id === item.variant_id,
      );
      if (existing) {
        return current.map((entry) =>
          entry.variant_id === item.variant_id
            ? { ...entry, quantity: entry.quantity + 1 }
            : entry,
        );
      }
      return [...current, { ...item, quantity: 1 }];
    });
  }

  function changeQuantity(variantId, delta) {
    setCart((current) =>
      current
        .map((item) =>
          item.variant_id === variantId
            ? { ...item, quantity: item.quantity + delta }
            : item,
        )
        .filter((item) => item.quantity > 0),
    );
  }

  function removeFromCart(variantId) {
    setCart((current) =>
      current.filter((item) => item.variant_id !== variantId),
    );
  }

  async function checkout() {
    setBusy(true);
    setMessage("");
    try {
      const order = await createOrder(
        token,
        deliveryArea.trim(),
        cart.map((item) => ({
          variant_id: item.variant_id,
          quantity: item.quantity,
        })),
      );
      setConfirmation(`Order #${order.order_id} placed successfully.`);
      setCart([]);
      setOrders(await getOrders(token));
    } catch (err) {
      setMessage(err.message);
      setMessageTone("error");
    } finally {
      setBusy(false);
    }
  }

  if (!token || !user) {
    return (
      <Login
        config={config}
        onLogin={handleLogin}
        onRegister={handleRegister}
      />
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <span className="eyebrow">{config.store_name}</span>
          <h1>Storefront</h1>
        </div>
        <nav>
          {TABS.map(([key, label]) => (
            <button
              type="button"
              key={key}
              className={tab === key ? "active" : ""}
              onClick={() => setTab(key)}
            >
              {label}
              {key === "cart" && cart.length > 0 && (
                <span className="cart-count">{cart.length}</span>
              )}
            </button>
          ))}
          <a
            href={import.meta.env.VITE_DASHBOARD_URL || "http://localhost:8501"}
            target="_blank"
            rel="noreferrer"
          >
            Analytics
          </a>
          <button type="button" onClick={logout}>
            Sign out
          </button>
        </nav>
      </header>

      <main className="content">
        <p className="welcome">
          Signed in as <strong>{user.full_name}</strong>
        </p>
        {message && <p className={messageTone}>{message}</p>}
        {tab === "catalog" && (
          <Catalog catalog={catalog} onAdd={addToCart} />
        )}
        {tab === "cart" && (
          <Cart
            items={cart}
            onQuantity={changeQuantity}
            onRemove={removeFromCart}
            deliveryArea={deliveryArea}
            onDeliveryArea={setDeliveryArea}
            onCheckout={checkout}
            busy={busy}
            confirmation={confirmation}
          />
        )}
        {tab === "orders" && <Orders orders={orders} />}
      </main>
    </div>
  );
}
