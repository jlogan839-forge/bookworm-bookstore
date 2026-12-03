import { Injectable, signal, computed } from '@angular/core';

export interface CartItem {
  isbn: string;
  title: string;
  price: number;
  quantity: number;
  stockQty: number;
}

const CART_KEY = 'bookworm_cart';

@Injectable({ providedIn: 'root' })
export class CartService {
  // The cart, saved in the browser so it survives a refresh
  readonly items = signal<CartItem[]>(this.load());

  // Total number of books, for the header badge
  readonly count = computed(() => this.items().reduce((sum, i) => sum + i.quantity, 0));

  // Price before tax (the server adds tax at checkout)
  readonly subtotal = computed(
    () => Math.round(this.items().reduce((sum, i) => sum + i.price * i.quantity, 0) * 100) / 100,
  );

  add(book: { isbn: string; title: string; price: number; stockQty: number }, quantity = 1) {
    // FR-07: a book with no stock can't go in the cart (#17)
    if (book.stockQty < 1) return;
    const existing = this.items().find((i) => i.isbn === book.isbn);
    if (existing) {
      this.updateQuantity(book.isbn, existing.quantity + quantity);
    } else {
      // FR-07: never add more copies than are in stock (#17)
      const allowed = Math.min(Math.floor(quantity), book.stockQty);
      if (allowed < 1) return;
      // Save only the cart fields, not the whole book from the API
      const { isbn, title, price, stockQty } = book;
      this.save([...this.items(), { isbn, title, price, stockQty, quantity: allowed }]);
    }
  }

  updateQuantity(isbn: string, quantity: number) {
    // FR-08: ignore anything that isn't a number, and only allow whole books (#18)
    if (!Number.isFinite(quantity)) return;
    quantity = Math.floor(quantity);
    if (quantity < 1) {
      this.remove(isbn);
      return;
    }
    this.save(
      this.items().map((i) =>
        i.isbn === isbn ? { ...i, quantity: Math.min(quantity, i.stockQty) } : i,
      ),
    );
  }

  remove(isbn: string) {
    this.save(this.items().filter((i) => i.isbn !== isbn));
  }

  clear() {
    this.save([]);
  }

  private save(items: CartItem[]) {
    this.items.set(items);
    try {
      localStorage.setItem(CART_KEY, JSON.stringify(items));
    } catch {}
  }

  private load(): CartItem[] {
    try {
      return JSON.parse(localStorage.getItem(CART_KEY) ?? '[]');
    } catch {
      return [];
    }
  }
}
