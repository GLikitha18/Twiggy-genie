import { useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowUp, Check, ChevronDown, CircleUserRound, Compass, Leaf, LogOut,
  MessageCircle, Search, ShieldCheck, Sparkles, UtensilsCrossed, X,
} from 'lucide-react';
import CartPanel from './components/CartPanel.jsx';
import ChatMessage from './components/ChatMessage.jsx';
import { api } from './services/api.js';

const initialMessage = {
  role: 'assistant',
  content: 'Hi, I’m Genie. Tell me what you’re craving, and I’ll find options that fit your profile. I’ll always show you a full order preview before anything is placed.',
};

function money(value) {
  return `₹${Number(value || 0).toLocaleString('en-IN')}`;
}

function AuthScreen({ onAuthenticated, notice }) {
  const [isSignup, setIsSignup] = useState(false);
  const [form, setForm] = useState({ name: '', email: '', password: '', city: 'Bengaluru', diet: 'veg', allergens: '', budget: '' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      const body = isSignup ? {
        ...form,
        allergens: form.allergens.trim().toLowerCase() === 'none'
          ? []
          : form.allergens.split(',').map((item) => item.trim()).filter(Boolean),
        budget: form.budget ? Number(form.budget) : null,
      } : { email: form.email, password: form.password };
      if (isSignup && !form.allergens.trim()) {
        setError("Enter your allergens, or type 'none' if you have no known allergens.");
        return;
      }
      const result = await api(isSignup ? '/api/signup' : '/api/login', {
        method: 'POST', body: JSON.stringify(body),
      });
      onAuthenticated(result);
    } catch (issue) {
      setError(issue.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="grid min-h-screen bg-cream lg:grid-cols-[1.05fr_.95fr]">
      <section className="relative hidden overflow-hidden bg-ink p-12 text-white lg:flex lg:flex-col lg:justify-between">
        <div className="absolute -right-32 -top-32 h-96 w-96 rounded-full bg-leaf/30 blur-3xl" />
        <div className="relative flex items-center gap-3">
          <span className="grid h-11 w-11 place-items-center rounded-2xl bg-lime text-leaf"><Leaf size={22} /></span>
          <span className="text-lg font-semibold">twiggy genie</span>
        </div>
        <div className="relative max-w-xl">
          <p className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/15 px-3 py-1.5 text-xs text-lime">
            <Sparkles size={14} /> Food, figured out.
          </p>
          <h1 className="text-5xl font-semibold leading-[1.12] tracking-tight">
            Your next meal,<br /><span className="text-lime">made simple.</span>
          </h1>
          <p className="mt-6 max-w-md text-base leading-7 text-white/65">
            Tell Genie what you need. Dietary rules, allergens, budget, and order confirmation are checked by the commerce backend.
          </p>
          <div className="mt-9 flex gap-3">
            {['40 sample intents', '3,000 dishes', 'Secure checkout'].map((label) => (
              <span key={label} className="rounded-full bg-white/10 px-3 py-2 text-xs text-white/75">{label}</span>
            ))}
          </div>
        </div>
        <p className="relative text-xs text-white/40">Twiggy Genie · India AI Open · Round 2</p>
      </section>
      <section className="flex items-center justify-center p-5 sm:p-10">
        <form onSubmit={submit} className="w-full max-w-md rounded-3xl border border-line bg-white p-7 shadow-soft sm:p-9">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-lime text-leaf"><Leaf size={21} /></span>
            <span className="font-semibold">twiggy genie</span>
          </div>
          <p className="eyebrow">{isSignup ? 'GET STARTED' : 'WELCOME BACK'}</p>
          <h2 className="mt-2 text-3xl font-semibold tracking-tight">{isSignup ? 'Create your account' : 'Sign in'}</h2>
          <p className="mt-2 text-sm text-muted">{isSignup ? 'Set your preferences so recommendations fit you.' : 'Pick up where your appetite left off.'}</p>
          {notice && <p role="status" className="mt-4 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-900">{notice}</p>}
          {error && <p role="alert" className="mt-5 rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
          <div className="mt-6 space-y-4">
            {isSignup && <label className="block text-sm font-medium">Name<input required className="field mt-1.5" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>}
            <label className="block text-sm font-medium">Email<input required type="email" className="field mt-1.5" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
            <label className="block text-sm font-medium">Password<input required type="password" minLength={8} className="field mt-1.5" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></label>
            {isSignup && (
              <>
                <div className="grid grid-cols-2 gap-3">
                  <label className="block text-sm font-medium">City<input required className="field mt-1.5" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} /></label>
                  <label className="block text-sm font-medium">Diet
                    <select className="field mt-1.5" value={form.diet} onChange={(e) => setForm({ ...form, diet: e.target.value })}>
                      <option value="veg">Vegetarian</option><option value="jain">Jain</option><option value="eggetarian">Eggetarian</option><option value="nonveg">Non-vegetarian</option>
                    </select>
                  </label>
                </div>
                <label className="block text-sm font-medium">Allergens <span className="font-normal text-muted">(type none if no known allergens)</span>
                  <input required className="field mt-1.5" placeholder="peanut, dairy — or none" value={form.allergens} onChange={(e) => setForm({ ...form, allergens: e.target.value })} />
                </label>
                <label className="block text-sm font-medium">Default budget <span className="font-normal text-muted">(₹ whole rupees, optional)</span>
                  <input type="number" min="1" step="1" className="field mt-1.5" value={form.budget} onChange={(e) => setForm({ ...form, budget: e.target.value })} />
                </label>
              </>
            )}
          </div>
          <button disabled={busy} className="mt-6 flex w-full items-center justify-center gap-2 rounded-2xl bg-leaf px-4 py-3 font-semibold text-white transition hover:bg-[#1d6b4d]">
            {busy ? 'Please wait…' : isSignup ? 'Create account' : 'Sign in'} <ArrowUp className="rotate-45" size={17} />
          </button>
          <p className="mt-5 text-center text-sm text-muted">
            {isSignup ? 'Already have an account?' : 'New to Twiggy Genie?'}{' '}
            <button type="button" className="font-semibold text-leaf hover:underline" onClick={() => { setError(''); setIsSignup(!isSignup); }}>
              {isSignup ? 'Sign in' : 'Create account'}
            </button>
          </p>
        </form>
      </section>
    </main>
  );
}

function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem('twiggy_token'));
  const [profile, setProfile] = useState(() => {
    try { return JSON.parse(sessionStorage.getItem('twiggy_profile') || 'null'); } catch { return null; }
  });
  const [active, setActive] = useState('chat');
  const [messages, setMessages] = useState([initialMessage]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [cart, setCart] = useState({ items: [], total: 0 });
  const [preview, setPreview] = useState(null);
  const [latestOrder, setLatestOrder] = useState(null);
  const [orders, setOrders] = useState([]);
  const [query, setQuery] = useState('');
  const [dishQuery, setDishQuery] = useState('');
  const [maxPrice, setMaxPrice] = useState('');
  const [restaurants, setRestaurants] = useState([]);
  const [browseState, setBrowseState] = useState('idle');
  const [searching, setSearching] = useState(false);
  const [profileForm, setProfileForm] = useState({});
  const [highValueChecked, setHighValueChecked] = useState(false);
  const feedRef = useRef(null);

  const cartCount = useMemo(() => cart.items.reduce((sum, item) => sum + item.quantity, 0), [cart]);

  async function refreshCart(currentToken = token) {
    if (!currentToken) return;
    const result = await api('/api/cart', { token: currentToken });
    setCart(result);
  }

  async function refreshOrders(currentToken = token) {
    if (!currentToken) return;
    const result = await api('/api/orders', { token: currentToken });
    setOrders(result);
  }

  function authenticated(result) {
    sessionStorage.setItem('twiggy_token', result.token);
    sessionStorage.setItem('twiggy_profile', JSON.stringify(result.profile));
    setToken(result.token);
    setProfile(result.profile);
    setProfileForm(result.profile);
  }

  useEffect(() => {
    if (!token) return;
    Promise.all([refreshCart(token), refreshOrders(token)]).catch((issue) => setError(issue.message));
    if (profile) setProfileForm(profile);
  }, [token]);

  useEffect(() => {
    feedRef.current?.scrollTo({ top: feedRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages, busy]);

  async function sendMessage(text = input, options = {}) {
    const message = text.trim();
    if (!message || busy) return;
    setError('');
    setInput('');
    setActive('chat');
    const history = messages.filter((item) => item.role === 'user' || item.role === 'assistant')
      .slice(-20).map(({ role, content }) => ({ role, content }));
    setMessages((items) => [...items, { role: 'user', content: message }]);
    setBusy(true);
    try {
      const result = await api('/api/chat', {
        method: 'POST',
        token,
        body: JSON.stringify({
          message,
          history,
          confirm_order: Boolean(options.confirmOrder),
          high_value_confirmed: Boolean(options.highValueConfirmed),
        }),
      });
      setMessages((items) => [...items, {
        role: 'assistant',
        content: result.message,
        mode: result.mode,
        toolCalls: result.tool_calls,
      }]);
      if (result.order_preview) {
        setPreview(result.order_preview);
        setHighValueChecked(false);
      }
      if (result.order) {
        setPreview(null);
        setLatestOrder(result.order);
        refreshOrders();
      }
      await refreshCart();
    } catch (issue) {
      setError(issue.message);
      setMessages((items) => [...items, { role: 'assistant', content: `I couldn't complete that: ${issue.message}` }]);
    } finally {
      setBusy(false);
    }
  }

  async function browse() {
    setSearching(true);
    setError('');
    setRestaurants([]);
    setBrowseState('loading');
    try {
      const params = new URLSearchParams({ city: profile?.city || 'Bengaluru' });
      if (profile?.diet) params.set('diet', profile.diet);
      if (profile?.allergens?.length) params.set('allergen', profile.allergens.join(','));
      if (query.trim()) params.set('cuisine', query.trim());
      if (dishQuery.trim()) params.set('dish_name', dishQuery.trim());
      if (maxPrice) params.set('max_price', maxPrice);
      const result = await api(`/api/restaurants?${params.toString()}`);
      setRestaurants(result.restaurants);
      setBrowseState(result.restaurants.length ? 'results' : 'empty');
    } catch (issue) {
      setRestaurants([]);
      setBrowseState('error');
      setError(issue.message);
    } finally {
      setSearching(false);
    }
  }

  async function addDish(dishId) {
    setBusy(true);
    setError('');
    try {
      await api('/api/cart/add', { method: 'POST', token, body: JSON.stringify({ dish_id: dishId, quantity: 1 }) });
      setPreview(null);
      await refreshCart();
    } catch (issue) {
      setError(issue.message);
    } finally {
      setBusy(false);
    }
  }

  async function changeQuantity(itemId, quantity) {
    try {
      if (quantity < 1) {
        await api(`/api/cart/items/${itemId}`, { method: 'DELETE', token });
      } else {
        await api(`/api/cart/items/${itemId}`, { method: 'PUT', token, body: JSON.stringify({ quantity }) });
      }
      setPreview(null);
      await refreshCart();
    } catch (issue) { setError(issue.message); }
  }

  async function removeItem(itemId) {
    try {
      await api(`/api/cart/items/${itemId}`, { method: 'DELETE', token });
      setPreview(null);
      await refreshCart();
    } catch (issue) { setError(issue.message); }
  }

  async function updateProfile(event) {
    event.preventDefault();
    setError('');
    if (typeof profileForm.allergens === 'string' && !profileForm.allergens.trim()) {
      setError("Enter your allergens, or type 'none' if you have no known allergens.");
      return;
    }
    try {
      const body = {
        name: profileForm.name,
        city: profileForm.city,
        address: profileForm.address || null,
        diet: profileForm.diet,
        allergens: typeof profileForm.allergens === 'string'
          ? profileForm.allergens.trim().toLowerCase() === 'none'
            ? []
            : profileForm.allergens.split(',').map((item) => item.trim()).filter(Boolean)
          : profileForm.allergens || [],
        budget: profileForm.budget ? Number(profileForm.budget) : null,
      };
      if (profileForm.lat !== '' && profileForm.lng !== '' && profileForm.lat != null && profileForm.lng != null) {
        body.lat = Number(profileForm.lat);
        body.lng = Number(profileForm.lng);
      }
      const result = await api('/api/profile', { method: 'PUT', token, body: JSON.stringify(body) });
      setProfile(result);
      sessionStorage.setItem('twiggy_profile', JSON.stringify(result));
      setProfileForm(result);
      setError('Profile saved. Existing order previews are invalidated after profile changes.');
    } catch (issue) { setError(issue.message); }
  }

  async function logout() {
    let logoutNotice = '';
    try {
      await api('/api/logout', { method: 'POST', token });
    } catch (issue) {
      logoutNotice = `Signed out locally, but server token revocation could not be confirmed: ${issue.message}`;
    }
    sessionStorage.removeItem('twiggy_token');
    sessionStorage.removeItem('twiggy_profile');
    setToken(null);
    setProfile(null);
    setMessages([initialMessage]);
    setCart({ items: [], total: 0 });
    setError(logoutNotice);
  }

  if (!token || !profile) return <AuthScreen onAuthenticated={authenticated} notice={error} />;

  const nav = [
    { id: 'chat', label: 'AI chat', icon: MessageCircle },
    { id: 'browse', label: 'Explore', icon: Compass },
    { id: 'orders', label: 'Orders', icon: UtensilsCrossed },
    { id: 'profile', label: 'Profile', icon: CircleUserRound },
  ];

  return (
    <div className="min-h-screen bg-cream">
      <header className="sticky top-0 z-20 border-b border-line bg-cream/90 backdrop-blur">
        <div className="mx-auto flex h-[68px] max-w-[1500px] items-center justify-between px-4 sm:px-7">
          <div className="flex items-center gap-3">
            <span className="grid h-10 w-10 place-items-center rounded-2xl bg-ink text-lime"><Leaf size={21} /></span>
            <div><p className="font-semibold leading-5">twiggy genie</p><p className="text-[11px] text-muted">Food, figured out.</p></div>
          </div>
          <nav className="hidden items-center gap-1 md:flex">
            {nav.map(({ id, label, icon: Icon }) => (
              <button key={id} onClick={() => setActive(id)}
                className={`flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium transition ${
                  active === id ? 'bg-white text-leaf shadow-sm' : 'text-muted hover:bg-white/70 hover:text-ink'
                }`}>
                <Icon size={16} />{label}
              </button>
            ))}
          </nav>
          <div className="flex items-center gap-2">
            <span className="hidden text-sm text-muted sm:inline">{profile.name || profile.email}</span>
            <button onClick={() => setActive('profile')} className="grid h-9 w-9 place-items-center rounded-full bg-lime/70 text-leaf" aria-label="Open profile">
              <CircleUserRound size={17} />
            </button>
            <button onClick={logout} className="icon-button" title="Sign out" aria-label="Sign out"><LogOut size={17} /></button>
          </div>
        </div>
        <nav className="flex gap-1 overflow-x-auto border-t border-line px-3 py-2 md:hidden">
          {nav.map(({ id, label, icon: Icon }) => (
            <button key={id} onClick={() => setActive(id)}
              className={`flex shrink-0 items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium ${active === id ? 'bg-white text-leaf shadow-sm' : 'text-muted'}`}>
              <Icon size={15} />{label}
            </button>
          ))}
        </nav>
      </header>

      <main className="mx-auto grid max-w-[1500px] gap-5 p-4 sm:p-7 xl:grid-cols-[minmax(0,1fr)_340px]">
        <section className="min-w-0">
          {error && (
            <div role="alert" className="mb-4 flex items-start justify-between gap-3 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
              <span>{error}</span><button aria-label="Dismiss" onClick={() => setError('')}><X size={16} /></button>
            </div>
          )}

          {active === 'chat' && (
            <div className="flex min-h-[calc(100vh-160px)] flex-col overflow-hidden rounded-3xl border border-line bg-white shadow-soft">
              <div className="flex items-center justify-between border-b border-line px-5 py-4 sm:px-7">
                <div className="flex items-center gap-3">
                  <span className="grid h-10 w-10 place-items-center rounded-2xl bg-lime/60 text-leaf"><Sparkles size={19} /></span>
                  <div><h1 className="font-semibold">Ask Genie</h1><p className="text-xs text-muted">{profile.city} · {profile.diet} · allergens checked</p></div>
                </div>
                <span className="hidden items-center gap-1.5 rounded-full bg-cream px-3 py-1.5 text-xs text-muted sm:flex">
                  <ShieldCheck size={14} className="text-leaf" /> Secure order flow
                </span>
              </div>
              <div ref={feedRef} className="scrollbar-thin flex-1 space-y-5 overflow-y-auto px-4 py-6 sm:px-7">
                {messages.map((message, index) => <ChatMessage key={index} message={message} />)}
                {busy && <div className="ml-12 flex items-center gap-2 text-sm text-muted"><span className="typing-dot" /><span className="typing-dot delay-1" /><span className="typing-dot delay-2" /> Genie is checking…</div>}
                {latestOrder && (
                  <div className="ml-12 rounded-2xl border border-leaf/20 bg-[#f2f8f2] p-4">
                    <p className="flex items-center gap-2 text-sm font-semibold text-leaf"><Check size={17} /> Order {latestOrder.status.toLowerCase()}</p>
                    <p className="mt-1 break-all text-sm">Order ID: {latestOrder.id} · food subtotal {money(latestOrder.total)}</p>
                    <p className="mt-1 text-xs text-muted">You can follow progress in Orders.</p>
                  </div>
                )}
              </div>
              {preview && (
                <div className="mx-4 mb-3 rounded-2xl border border-leaf/25 bg-[#f7fbef] p-4 sm:mx-7">
                  <div className="flex items-start justify-between gap-3">
                    <div><p className="eyebrow text-leaf">ORDER PREVIEW · {preview.restaurant_name}</p>
                      <div className="mt-2 space-y-1">
                        {preview.items.map((item, index) => <p key={index} className="text-sm">{item.quantity} × {item.dish_name} <span className="text-muted">· {money(item.line_total)}</span></p>)}
                      </div>
                    </div>
                    <button className="icon-button" aria-label="Dismiss preview" onClick={() => setPreview(null)}><X size={16} /></button>
                  </div>
                  <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-leaf/15 pt-3">
                    <div>
                      <p className="text-sm font-semibold">Food subtotal {money(preview.subtotal ?? preview.total)}</p>
                      <p className="mt-1 max-w-md text-xs text-muted">{preview.pricing_note}</p>
                      <p className="text-xs text-muted">{preview.eta_minutes ? `Estimated ${preview.eta_minutes} min` : preview.eta_note}</p>
                    </div>
                    <div className="flex flex-col items-end gap-2">
                      {preview.requires_high_value_confirmation && (
                        <label className="flex items-center gap-2 text-xs text-amber-800">
                          <input type="checkbox" checked={highValueChecked} onChange={(e) => setHighValueChecked(e.target.checked)} />
                          I explicitly approve this order over ₹2,000
                        </label>
                      )}
                      <button disabled={busy || (preview.requires_high_value_confirmation && !highValueChecked)}
                        onClick={() => sendMessage('Yes, place this order.', { confirmOrder: true, highValueConfirmed: highValueChecked })}
                        className="rounded-xl bg-leaf px-4 py-2 text-sm font-semibold text-white hover:bg-[#1d6b4d]">
                        Confirm order
                      </button>
                    </div>
                  </div>
                </div>
              )}
              <form className="border-t border-line p-4 sm:px-7 sm:py-5" onSubmit={(event) => { event.preventDefault(); sendMessage(); }}>
                <div className="flex items-end gap-2 rounded-2xl border border-line bg-cream/70 p-2 focus-within:border-leaf/50">
                  <textarea rows="1" value={input} onChange={(event) => setInput(event.target.value)}
                    onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); sendMessage(); } }}
                    className="max-h-32 min-h-10 flex-1 resize-none bg-transparent px-3 py-2 text-sm outline-none placeholder:text-muted"
                    placeholder="Try “spicy vegetarian food under ₹300”…" aria-label="Message Genie" />
                  <button disabled={busy || !input.trim()} className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-ink text-white transition hover:bg-leaf" aria-label="Send message"><ArrowUp size={18} /></button>
                </div>
                <p className="mt-2 text-center text-[11px] text-muted">Genie recommends; backend guardrails validate every cart action.</p>
              </form>
            </div>
          )}

          {active === 'browse' && (
            <div className="rounded-3xl border border-line bg-white p-5 shadow-soft sm:p-7">
              <div className="flex items-start justify-between">
                <div><p className="eyebrow">DISCOVER</p><h1 className="mt-1 text-2xl font-semibold">Explore your city</h1><p className="mt-1 text-sm text-muted">Showing open restaurants and dishes matching your profile.</p></div>
                <span className="hidden h-11 w-11 place-items-center rounded-2xl bg-lime/60 text-leaf sm:grid"><Compass size={20} /></span>
              </div>
              <form className="mt-6 grid gap-3 sm:grid-cols-[1fr_1fr_150px_auto]" onSubmit={(event) => { event.preventDefault(); browse(); }}>
                <label className="relative"><Search className="absolute left-3 top-3 text-muted" size={17} /><input className="field pl-10" placeholder="Cuisine (optional)" value={query} onChange={(e) => setQuery(e.target.value)} /></label>
                <input className="field" placeholder="Dish name (optional)" value={dishQuery} onChange={(e) => setDishQuery(e.target.value)} />
                <input type="number" min="0" className="field" placeholder="Max dish price ₹" value={maxPrice} onChange={(e) => setMaxPrice(e.target.value)} />
                <button disabled={searching} className="rounded-2xl bg-ink px-5 py-3 text-sm font-semibold text-white hover:bg-leaf">{searching ? 'Searching…' : 'Search'}</button>
              </form>
              {!restaurants.length ? (
                <div className="mt-8 rounded-2xl bg-cream p-8 text-center">
                  <p className="font-medium">{browseState === 'loading' ? 'Searching the menu…' : browseState === 'empty' ? 'No matching restaurants found' : browseState === 'error' ? 'Restaurant results could not be loaded' : 'Ready when you are'}</p>
                  <p className="mt-1 text-sm text-muted">{browseState === 'empty' ? 'Try another cuisine, dish name, or price limit.' : browseState === 'error' ? 'Check the error above, then retry your search.' : 'Search to see matching restaurants and dishes from the imported dataset.'}</p>
                </div>
              ) : (
                <div className="mt-6">
                  <p className="mb-3 text-sm text-muted">{restaurants.length} matching restaurants</p>
                  <div className="grid gap-4 md:grid-cols-2">
                  {restaurants.map(({ restaurant, matching_dishes, estimated_eta_minutes }) => (
                    <article key={restaurant.id} className="rounded-2xl border border-line p-4">
                      <div className="flex justify-between gap-3">
                        <div><p className="font-semibold">{restaurant.name}</p><p className="mt-1 text-xs text-muted">{restaurant.cuisine} · {restaurant.city}</p></div>
                        <span className="h-fit rounded-full bg-cream px-2.5 py-1 text-xs font-medium">★ {restaurant.rating}</span>
                      </div>
                      {estimated_eta_minutes && <p className="mt-2 text-xs text-leaf">Up to {estimated_eta_minutes} min for matching dishes</p>}
                      <div className="mt-4 space-y-2">
                        {matching_dishes.slice(0, 4).map((dish) => (
                          <div key={dish.id} className="flex items-center justify-between gap-2 rounded-xl bg-cream/70 p-2.5">
                            <div className="min-w-0"><p className="truncate text-sm font-medium">{dish.name}</p><p className="text-xs text-muted">{money(dish.price)} · spice {dish.spice_level}/5</p></div>
                            <button onClick={() => addDish(dish.id)} disabled={busy} className="rounded-lg bg-white px-3 py-1.5 text-xs font-semibold text-leaf shadow-sm hover:bg-lime/40">Add</button>
                          </div>
                        ))}
                      </div>
                    </article>
                  ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {active === 'orders' && (
            <div className="rounded-3xl border border-line bg-white p-5 shadow-soft sm:p-7">
              <p className="eyebrow">YOUR ACTIVITY</p><h1 className="mt-1 text-2xl font-semibold">Orders</h1>
              {!orders.length ? <p className="mt-6 rounded-2xl bg-cream p-6 text-sm text-muted">You don’t have any orders yet.</p> : (
                <div className="mt-6 space-y-3">
                  {orders.map((order) => (
                    <article key={order.id} className="rounded-2xl border border-line p-4">
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <div><p className="font-semibold">{order.items.map((item) => `${item.quantity} × ${item.dish_name}`).join(', ')}</p><p className="mt-1 break-all text-xs text-muted">Order {order.id} · {new Date(order.created_at).toLocaleString()}</p></div>
                        <span className="rounded-full bg-lime/40 px-3 py-1 text-xs font-semibold text-leaf">{order.status.replaceAll('_', ' ')}</span>
                      </div>
                      <div className="mt-3 flex items-center justify-between border-t border-line pt-3">
                        <div className="text-right">
                          <span className="text-sm font-semibold">Food subtotal {money(order.total)}</span>
                          <p className="mt-1 text-xs text-muted">Taxes and delivery charges are not configured or included.</p>
                        </div>
                        {['PLACED', 'ACCEPTED'].includes(order.status) && (
                          <button onClick={async () => { try { await api(`/api/orders/${order.id}/cancel`, { method: 'POST', token }); await refreshOrders(); } catch (issue) { setError(issue.message); } }}
                            className="text-xs font-semibold text-red-700 hover:underline">Cancel order</button>
                        )}
                      </div>
                      <div className="mt-3 flex flex-wrap gap-2">
                        {order.history.map((event, index) => <span key={index} className={`rounded-full px-2.5 py-1 text-[10px] ${event.status === order.status ? 'bg-leaf text-white' : 'bg-cream text-muted'}`}>{event.status.replaceAll('_', ' ')}</span>)}
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </div>
          )}

          {active === 'profile' && (
            <form onSubmit={updateProfile} className="rounded-3xl border border-line bg-white p-5 shadow-soft sm:p-7">
              <p className="eyebrow">PERSONALIZE</p><h1 className="mt-1 text-2xl font-semibold">Your profile</h1>
              <p className="mt-1 text-sm text-muted">These restrictions are enforced server-side for cart and order actions.</p>
              <div className="mt-6 grid gap-4 sm:grid-cols-2">
                {[
                  ['name', 'Name'], ['city', 'City'], ['address', 'Delivery address'],
                  ['allergens', 'Allergens (comma separated, or none)'], ['budget', 'Default budget (₹ whole rupees)'],
                  ['lat', 'Delivery latitude'], ['lng', 'Delivery longitude'],
                ].map(([field, label]) => (
                  <label key={field} className="text-sm font-medium">{label}
                    <input type={field === 'budget' || field === 'lat' || field === 'lng' ? 'number' : 'text'}
                      min={field === 'budget' ? 1 : undefined}
                      step={field === 'lat' || field === 'lng' ? 'any' : undefined}
                      className="field mt-1.5" value={profileForm[field] ?? ''}
                      onChange={(event) => setProfileForm({ ...profileForm, [field]: event.target.value })} />
                  </label>
                ))}
                <label className="text-sm font-medium">Diet
                  <select className="field mt-1.5" value={profileForm.diet || 'veg'} onChange={(event) => setProfileForm({ ...profileForm, diet: event.target.value })}>
                    <option value="veg">Vegetarian</option><option value="jain">Jain</option><option value="eggetarian">Eggetarian</option><option value="nonveg">Non-vegetarian</option>
                  </select>
                </label>
              </div>
              <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
                <p className="text-xs text-muted">Email: {profile.email}</p>
                <button className="rounded-xl bg-leaf px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#1d6b4d]">Save profile</button>
              </div>
            </form>
          )}
        </section>

        <section className="h-[420px] xl:sticky xl:top-[92px] xl:h-[calc(100vh-116px)]">
          <div className="relative h-full">
            <div className="absolute -top-2 right-3 z-10 rounded-full bg-ink px-3 py-1 text-xs font-medium text-white shadow">
              {cartCount} {cartCount === 1 ? 'item' : 'items'} · {money(cart.total)}
            </div>
            <CartPanel cart={cart} loading={busy} onChangeQuantity={changeQuantity} onRemove={removeItem} />
          </div>
        </section>
      </main>
      <footer className="mx-auto flex max-w-[1500px] items-center justify-between px-5 pb-5 text-[11px] text-muted">
        <span>Dataset-backed suggestions · every order requires your confirmation</span>
        <span className="hidden items-center gap-1 sm:flex"><ShieldCheck size={13} /> Private to your account</span>
      </footer>
    </div>
  );
}

export default App;
