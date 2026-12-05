import { useEffect, useState } from "react";
import { Plus, Trash2, Check, Package } from "lucide-react";
import { Card, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Field } from "@/components/ui/Field";
import { Pill } from "@/components/ui/Pill";
import { FullPageLoader, EmptyState } from "@/components/ui/States";
import { pantryService, type PantryItem } from "@/services/pantry";

export function Pantry() {
  const [items, setItems] = useState<PantryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [name, setName] = useState("");
  const [qty, setQty] = useState("");
  const [unit, setUnit] = useState("");
  const [adding, setAdding] = useState(false);

  async function refresh() {
    setItems(await pantryService.list());
  }

  useEffect(() => {
    refresh().finally(() => setLoading(false));
  }, []);

  async function add(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setAdding(true);
    try {
      await pantryService.add(name.trim(), qty === "" ? null : Number(qty), unit.trim());
      setName("");
      setQty("");
      setUnit("");
      await refresh();
    } finally {
      setAdding(false);
    }
  }

  async function remove(id: number) {
    await pantryService.remove(id);
    await refresh();
  }

  if (loading) return <FullPageLoader label="Loading pantry" />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">My Pantry</h1>
        <Pill accent="mint">{items.length} items</Pill>
      </div>

      <p className="text-[0.85rem] text-ink-secondary">
        Add what you already have at home. NUTRIVA prioritises these ingredients
        when it builds your meal plan, so you cook with what's on hand.
      </p>

      {/* Add form */}
      <Card>
        <CardHeader eyebrow="Add" title="Add a pantry item" />
        <form onSubmit={add} className="grid gap-3 sm:grid-cols-[1fr_auto_auto_auto] sm:items-end">
          <Field
            label="Food"
            placeholder="e.g. Cooked toor dal"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <Field
            label="Qty"
            type="number"
            placeholder="500"
            value={qty}
            onChange={(e) => setQty(e.target.value)}
            className="sm:w-24"
          />
          <Field
            label="Unit"
            placeholder="g"
            value={unit}
            onChange={(e) => setUnit(e.target.value)}
            className="sm:w-24"
          />
          <Button type="submit" loading={adding}>
            <Plus className="h-4 w-4" /> Add
          </Button>
        </form>
        <p className="mt-2 text-[0.72rem] text-ink-muted">
          Tip: match a dataset food name (like "Paneer" or "Cooked brown rice") and
          it will be used directly in meal generation. Quantity is optional.
        </p>
      </Card>

      {/* Items */}
      {items.length === 0 ? (
        <Card>
          <EmptyState
            icon={<Package className="h-6 w-6" />}
            title="Your pantry is empty"
            description="Add a few ingredients to unlock pantry-first meal planning."
          />
        </Card>
      ) : (
        <Card>
          <CardHeader eyebrow="In your pantry" title="Items" />
          <ul className="divide-y divide-line">
            {items.map((it) => (
              <li key={it.id} className="flex items-center justify-between gap-3 py-2.5">
                <div className="flex items-center gap-2.5">
                  <span className="text-sm text-ink">{it.name}</span>
                  {it.matched && (
                    <span className="inline-flex items-center gap-1 rounded-pill bg-brand/12 px-2 py-0.5 text-[0.62rem] text-brand">
                      <Check className="h-3 w-3" /> matched
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-3">
                  {it.quantity != null && (
                    <span className="metric text-[0.78rem] text-ink-secondary">
                      {it.quantity} {it.unit}
                    </span>
                  )}
                  <button
                    onClick={() => remove(it.id)}
                    className="rounded p-1 text-ink-muted hover:text-danger"
                    aria-label="Remove"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
