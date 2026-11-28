// A correct, well-tested TypeScript module: PARADOX should report nothing medium or higher here.
export class Formatter {
  constructor() {}

  currency(cents: number, code = "USD"): string {
    if (!Number.isInteger(cents)) throw new TypeError("cents must be an integer");
    return new Intl.NumberFormat("en-US", { style: "currency", currency: code }).format(cents / 100);
  }
}

export async function loadRates(url: string): Promise<Record<string, number>> {
  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`rates request failed: ${res.status}`);
    return await res.json();
  } catch (err) {
    console.error("could not load rates", err);
    throw err;
  }
}

export const noop = (): void => {};

export function onSubmit(form: { email: string }, save: (e: string) => Promise<void>) {
  return save(form.email.trim());
}

export const defaults = () => ({ currency: "USD", locale: "en-US" });
