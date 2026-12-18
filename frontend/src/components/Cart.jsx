import { money } from "../utils";

export default function Cart({
  items,
  onQuantity,
  onRemove,
  deliveryArea,
  onDeliveryArea,
  onCheckout,
  busy,
  confirmation,
}) {
  const total = items.reduce(
    (sum, item) => sum + item.unit_selling_price * item.quantity,
    0,
  );

  if (!items.length) {
    return (
      <section className="empty-state">
        <h2>Your cart is empty</h2>
        <p>Add a product variant from the catalog to get started.</p>
      </section>
    );
  }

  return (
    <section>
      <div className="section-heading">
        <div>
          <span className="eyebrow">Checkout</span>
          <h2>Your cart</h2>
        </div>
        <span className="badge">{items.length} items</span>
      </div>

      <div className="cart-layout">
        <div className="cart-items">
          {items.map((item) => (
            <article className="cart-item" key={item.variant_id}>
              <div>
                <h3>{item.product_name}</h3>
                <p>{item.variant_name}</p>
              </div>
              <div className="quantity">
                <button
                  type="button"
                  onClick={() => onQuantity(item.variant_id, -1)}
                  aria-label={`Decrease ${item.product_name}`}
                >
                  -
                </button>
                <span>{item.quantity}</span>
                <button
                  type="button"
                  onClick={() => onQuantity(item.variant_id, 1)}
                  aria-label={`Increase ${item.product_name}`}
                >
                  +
                </button>
              </div>
              <strong>{money(item.unit_selling_price * item.quantity)}</strong>
              <button
                type="button"
                className="link-button"
                onClick={() => onRemove(item.variant_id)}
              >
                Remove
              </button>
            </article>
          ))}
        </div>

        <aside className="checkout-card">
          <h3>Order summary</h3>
          <div className="summary-row">
            <span>Subtotal</span>
            <strong>{money(total)}</strong>
          </div>
          <label>
            Delivery area
            <input
              value={deliveryArea}
              onChange={(event) => onDeliveryArea(event.target.value)}
              placeholder="Indiranagar"
              maxLength={100}
              required
            />
          </label>
          <button
            type="button"
            className="primary-button"
            onClick={onCheckout}
            disabled={busy || deliveryArea.trim().length < 2}
          >
            {busy ? "Placing order..." : "Place order"}
          </button>
          {confirmation && <p className="success">{confirmation}</p>}
        </aside>
      </div>
    </section>
  );
}
