import { Minus, Plus, ShoppingBag, Trash2 } from 'lucide-react';

function money(value) {
  return `₹${Number(value || 0).toLocaleString('en-IN')}`;
}

export default function CartPanel({ cart, onChangeQuantity, onRemove, loading }) {
  return (
    <aside className="flex h-full flex-col rounded-3xl border border-line bg-white p-5 shadow-soft">
      <div className="mb-5 flex items-center justify-between">
        <div>
          <p className="eyebrow">YOUR ORDER</p>
          <h2 className="mt-1 text-xl font-semibold">Cart</h2>
        </div>
        <span className="grid h-10 w-10 place-items-center rounded-2xl bg-lime/50 text-leaf">
          <ShoppingBag size={19} />
        </span>
      </div>
      {!cart?.items?.length ? (
        <div className="flex flex-1 flex-col items-center justify-center py-10 text-center">
          <div className="mb-3 grid h-14 w-14 place-items-center rounded-2xl bg-cream text-muted">
            <ShoppingBag size={22} />
          </div>
          <p className="font-medium">Your cart is waiting</p>
          <p className="mt-1 max-w-48 text-sm text-muted">Ask Genie for ideas or browse the menu.</p>
        </div>
      ) : (
        <>
          <div className="min-h-0 flex-1 space-y-3 overflow-y-auto">
            {cart.items.map((item) => (
              <div key={item.item_id} className="rounded-2xl border border-line p-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold">{item.dish_name}</p>
                    <p className="mt-1 truncate text-xs text-muted">{item.restaurant_name}</p>
                    <p className="mt-2 text-sm font-semibold">{money(item.line_total)}</p>
                  </div>
                  <button className="icon-button text-muted hover:text-red-600" aria-label="Remove item"
                    onClick={() => onRemove(item.item_id)} disabled={loading}>
                    <Trash2 size={15} />
                  </button>
                </div>
                <div className="mt-3 flex items-center gap-2">
                  <button className="quantity-button" aria-label="Decrease quantity"
                    onClick={() => onChangeQuantity(item.item_id, item.quantity - 1)} disabled={loading || item.quantity <= 1}>
                    <Minus size={13} />
                  </button>
                  <span className="w-6 text-center text-sm font-medium">{item.quantity}</span>
                  <button className="quantity-button" aria-label="Increase quantity"
                    onClick={() => onChangeQuantity(item.item_id, item.quantity + 1)} disabled={loading}>
                    <Plus size={13} />
                  </button>
                </div>
              </div>
            ))}
          </div>
          <div className="mt-5 border-t border-line pt-4">
            <div className="flex justify-between text-base font-semibold">
              <span>Food subtotal</span><span>{money(cart.total)}</span>
            </div>
            <p className="mt-2 text-xs text-muted">Taxes and delivery charges are not configured or included. Delivery ETA appears in your order preview.</p>
          </div>
        </>
      )}
    </aside>
  );
}
