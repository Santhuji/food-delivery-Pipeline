import { money } from "../utils";

export default function Orders({ orders }) {
  if (!orders.length) {
    return (
      <section className="empty-state">
        <h2>No orders yet</h2>
        <p>Your placed orders will appear here.</p>
      </section>
    );
  }

  return (
    <section>
      <div className="section-heading">
        <div>
          <span className="eyebrow">History</span>
          <h2>Your orders</h2>
        </div>
        <span className="badge">
          {orders.length} {orders.length === 1 ? "order" : "orders"}
        </span>
      </div>

      <div className="order-list">
        {orders.map((order) => (
          <article className="order-card" key={order.order_id}>
            <div className="order-top">
              <div>
                <h3>Order #{order.order_id}</h3>
                <p>{order.order_datetime}</p>
              </div>
              <span className={`status ${order.order_status}`}>
                {order.order_status}
              </span>
            </div>
            <p className="area">{order.delivery_area}</p>
            <ul>
              {order.items.map((item) => (
                <li key={`${item.product_name}-${item.variant_name}`}>
                  <span>
                    {item.quantity} × {item.product_name} ({item.variant_name})
                  </span>
                  <span>{money(item.line_total)}</span>
                </li>
              ))}
            </ul>
            <div className="summary-row">
              <span>Total</span>
              <strong>{money(order.total_amount)}</strong>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
