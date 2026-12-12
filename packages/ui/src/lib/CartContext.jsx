"use client";

import { createContext, useContext, useEffect, useState } from "react";

const CartCtx = createContext(null);
const KEY = "rdv_cart";

// Basket kept in the browser until online checkout is connected.
export function CartProvider({ children }) {
  const [items, setItems] = useState([]);
  const [loaded, setLoaded] = useState(false);
  useEffect(() => { setItems(JSON.parse(localStorage.getItem(KEY) || "[]")); setLoaded(true); }, []);
  useEffect(() => { if (loaded) localStorage.setItem(KEY, JSON.stringify(items)); }, [items, loaded]);

  const add = (p) => setItems((cur) => cur.some((i) => i.id === p.id)
    ? cur.map((i) => (i.id === p.id ? { ...i, qty: i.qty + 1 } : i))
    : [...cur, { id: p.id, name: p.name, price_pence: p.price_pence || 0, category: p.category, qty: 1 }]);
  const setQty = (id, qty) => setItems((cur) => (qty < 1 ? cur.filter((i) => i.id !== id) : cur.map((i) => (i.id === id ? { ...i, qty } : i))));
  const count = items.reduce((n, i) => n + i.qty, 0);
  const total = items.reduce((n, i) => n + i.qty * (i.price_pence || 0), 0) / 100;

  const clear = () => { setItems([]); localStorage.removeItem(KEY); };

  return <CartCtx.Provider value={{ items, add, setQty, count, total, clear }}>{children}</CartCtx.Provider>;
}

export const useCart = () => useContext(CartCtx);