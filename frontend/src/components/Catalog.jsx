import { money } from "../utils";

export default function Catalog({ catalog, onAdd }) {
  return (
    <section>
      <div className="section-heading">
        <div>
          <span className="eyebrow">Catalog</span>
          <h2>Choose your products</h2>
        </div>
        <span className="badge">{catalog.length} variants</span>
      </div>

      <div className="product-grid">
        {catalog.map((item) => (
          <article className="product-card" key={item.variant_id}>
            <div className="product-meta">
              <span className="tag">{item.product_type}</span>
              <span className="brand">{item.brand}</span>
            </div>
            <h3>{item.product_name}</h3>
            <p className="variant">{item.variant_name}</p>
            <div className="product-footer">
              <div>
                <strong>{money(item.unit_selling_price)}</strong>
                <small>per pack</small>
              </div>
              <button type="button" onClick={() => onAdd(item)}>
                Add
              </button>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
